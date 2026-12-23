"""latex_app/comprobacion.py — la sintaxis de un .tex mientras se escribe, sin compilar (sin Qt; solo lee).

Lo que TeXstudio marca en línea: entornos y llaves sin su pareja, `$` sin cerrar, referencias a etiquetas que no
existen, citas que no están en los `.bib`, etiquetas repetidas, filas con más celdas que columnas, archivos de `\\input`
que faltan y `\\label` antes de su `\\caption`. Cada hallazgo dice qué hacer. No opina de estilo (eso es del revisor del
marco) ni sustituye a la compilación: si duda, calla.
"""

from __future__ import annotations

import re
from pathlib import Path

from latex_app import edicion_latex as el
from latex_app import estructura as es

_REF = re.compile(r"\\(?P<o>" + "|".join(es.ORDENES_REF) + r")\*?\s*\{(?P<v>[^{}]*)\}")
_CITA = re.compile(r"\\(?P<o>" + "|".join(sorted(es.ORDENES_CITA, key=len, reverse=True)) + r")\*?\s*(?:\[[^\]]*\]\s*){0,2}\{(?P<v>[^{}]*)\}")
_LABEL = re.compile(r"\\label\s*\{([^{}]+)\}")
_INCLUYE = re.compile(r"\\(?:input|include|subfile)\s*\{([^{}#\\]+)\}")
MATEMATICOS = ("equation", "equation*", "align", "align*", "gather", "gather*", "multline", "multline*", "eqnarray", "math", "displaymath")


def comprobar(texto: str, etiquetas: set[str] | None = None, claves: set[str] | None = None, carpetas: list[str] = (),
              ajenas: set[str] = frozenset()) -> list[dict]:
    """`etiquetas` y `claves`: las del proyecto (`None`: no se sabe, no se comprueban); `ajenas`: etiquetas definidas en
    otros archivos (para las repetidas); `carpetas`: dónde se busca lo que se incluye."""
    t = el.enmascarar(texto)
    salida: list[dict] = []
    inicios = [0] + [m.end() for m in re.finditer("\n", t)]

    def hallazgo(pos: int, nivel: str, titulo: str, accion: str = "", causa: str = "") -> None:
        import bisect
        n = bisect.bisect_right(inicios, pos)
        salida.append({"nivel": nivel, "titulo": titulo, "linea": n, "columna": pos - inicios[n - 1], "accion": accion, "causa": causa,
                       "mensaje": titulo, "detalle": texto[inicios[n - 1]:(inicios[n] - 1 if n < len(inicios) else len(texto))].strip()[:160]})

    # --- entornos
    cerrados, abiertos, sueltos = el.entornos(texto)
    for e in abiertos:
        hallazgo(e.a, "error", f"«{e.nombre}» no se cierra", f"Falta \\end{{{e.nombre}}} (Alt+Intro lo escribe en el cursor).")
    for nombre, pos in sueltos:
        hallazgo(pos, "error", f"\\end{{{nombre}}} sin su \\begin", f"Falta \\begin{{{nombre}}} antes, o sobra este \\end.")

    # --- llaves
    pila = []
    for m in re.finditer(r"\\[\s\S]|[{}]", t):
        if m[0] == "{":
            pila.append(m.start())
        elif m[0] == "}":
            if pila:
                pila.pop()
            else:
                hallazgo(m.start(), "error", "Sobra una llave «}»", "Quítala o abre su pareja antes.")
    for p in pila[:3]:
        hallazgo(p, "error", "Una llave «{» no se cierra", "Ciérrala donde termina su argumento.")

    # --- el modo matemático: un número impar de $ en un párrafo
    pos = 0
    for parrafo in re.split(r"(\n[ \t]*\n)", t):
        if parrafo.strip() and "\\def" not in parrafo and "\\catcode" not in parrafo and ">{$" not in parrafo:
            dolares = [m.start() for m in re.finditer(r"(?<!\\)(?:\\\\)*\$", parrafo.replace("$$", "  "))]
            if len(dolares) % 2:
                hallazgo(pos + dolares[-1], "error", "Un «$» no se cierra en este párrafo", "Cierra la fórmula o escribe \\$ si es un signo de dinero.")
        pos += len(parrafo)

    # --- etiquetas, referencias y citas
    propias: dict[str, int] = {}
    for m in _LABEL.finditer(t):
        nombre = m[1].strip()
        if nombre in propias or nombre in ajenas:
            hallazgo(m.start(), "aviso", f"La etiqueta «{nombre}» está repetida", "Cámbiale el nombre: \\ref solo puede apuntar a una.",
                     "Ya se define " + (f"en la línea {t.count(chr(10), 0, propias[nombre]) + 1}." if nombre in propias else "en otro archivo del proyecto."))
        propias.setdefault(nombre, m.start())
    if etiquetas is not None:
        conocidas = etiquetas | set(propias)
        for m in _REF.finditer(t):
            for v in (x.strip() for x in m["v"].split(",")):
                if v and v not in conocidas and "#" not in v and "\\" not in v:
                    hallazgo(m.start(), "aviso", f"No hay ninguna \\label{{{v}}}", "Revisa el nombre (Ctrl+Espacio dentro de las llaves muestra las que hay).")
    if claves is not None:
        for m in _CITA.finditer(t):
            for v in (x.strip() for x in m["v"].split(",")):
                if v and v != "*" and v not in claves and "#" not in v and "\\" not in v:
                    hallazgo(m.start(), "aviso", f"La cita «{v}» no está en los .bib del proyecto",
                             "Añádela a la bibliografía o revisa la clave (Ctrl+Espacio las muestra).")

    # --- tablas: más celdas que columnas
    for e in cerrados:
        if e.nombre in el.CON_COLUMNAS:
            tabla = el.tabla_en(texto, e.a2)
            if tabla is None or tabla.entorno.a != e.a or not tabla.columnas.strip() or re.search(r"\\|#", tabla.columnas):
                continue
            n = len(el.columnas_de(tabla.columnas))
            for fila in tabla.filas:
                k = sum(map(el._espacio, fila.celdas))
                if k > n:
                    hallazgo(fila.celdas_a[0], "error", f"La fila tiene {k} celdas y la tabla {n} columna{'' if n == 1 else 's'}",
                             "Quita un «&», añade una columna a la especificación o escribe \\& si es el signo.")
        # --- \label antes de \caption: numera la sección, no la figura
        elif e.nombre in es.FLOTANTES and e.nombre != "frame":
            dentro = t[e.a2:e.b]
            a, b = dentro.find("\\label"), re.search(r"\\caption(?!setup|of)", dentro)
            if a >= 0 and b and a < b.start() and "subfigure" not in dentro and "\\subcaption" not in dentro:
                hallazgo(e.a2 + a, "aviso", "\\label va antes de \\caption", "Ponla después: si no, \\ref da el número de la sección y no el de la figura o tabla.")

    # --- archivos incluidos que no están
    if carpetas:
        for m in _INCLUYE.finditer(t):
            r = m[1].strip()
            if not any((Path(c) / (r + s)).is_file() for c in carpetas for s in ("", ".tex")):
                hallazgo(m.start(), "aviso", f"No se encuentra «{r}»", "Revisa la ruta: es relativa al documento principal.")
    return salida

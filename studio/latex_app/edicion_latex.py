"""latex_app/edicion_latex.py — las operaciones de edición que saben LaTeX (sin Qt): entornos, órdenes, tablas,
etiquetas y bibliografía. Completan las de `gui_comun.edicion` (líneas, palabras, pares) con la misma firma:
`f(texto, inicio, fin, arg) -> (texto, inicio, fin) | None`; la ventana las registra en su editor y las pide por nombre.

Todas miran el texto con los comentarios y lo literal (verbatim, lstlisting, minted, `\\verb`) tapados con espacios
(`enmascarar`), así que las posiciones no se mueven y un `&` o un `\\begin` de un ejemplo de código no cuentan.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

LITERALES = ("verbatim", "verbatim*", "Verbatim", "lstlisting", "minted", "comment", "filecontents", "filecontents*")
_LITERAL = re.compile(r"\\begin\s*\{(" + "|".join(re.escape(x) for x in LITERALES) + r")\}.*?(?:\\end\s*\{\1\}|\Z)", re.S)
_COMENTARIO = re.compile(r"(?<!\\)((?:\\\\)*)%[^\n]*")
_VERB = re.compile(r"\\(?:verb\*?|lstinline)([^\sA-Za-z*{\[]).*?\1")
_ENTORNO = re.compile(r"\\(begin|end)\s*\{([^{}\n]*)\}")
TABLAS = ("tabular", "tabular*", "tabularx", "tabulary", "longtable", "tblr", "array", "matrix", "pmatrix", "bmatrix", "Bmatrix",
          "vmatrix", "Vmatrix", "smallmatrix", "cases", "align", "align*", "aligned", "alignat", "alignat*", "split", "eqnarray", "eqnarray*")
CON_COLUMNAS = ("tabular", "tabular*", "tabularx", "tabulary", "longtable", "array")
_ANCHO_ANTES = ("tabular*", "tabularx", "tabulary")
ORDENES_ETIQUETA = "label|ref|eqref|pageref|autoref|nameref|vref|cref|Cref|labelcref|cpageref|crefrange|subref|hyperref"


def _tapar(m: re.Match) -> str:
    return re.sub(r"[^\n]", " ", m.group(0))


def enmascarar(texto: str) -> str:
    """El texto con comentarios y bloques literales tapados con espacios, del mismo largo y con las mismas líneas."""
    t = _LITERAL.sub(lambda m: m.group(0)[:m.group(0).index("}") + 1] + re.sub(r"[^\n]", " ", m.group(0)[m.group(0).index("}") + 1:
                     (m.group(0).rfind("\\end") if m.group(0).endswith("}") and "\\end" in m.group(0) else len(m.group(0)))])
                     + (m.group(0)[m.group(0).rfind("\\end"):] if m.group(0).endswith("}") and "\\end" in m.group(0) else ""), texto)
    t = _VERB.sub(_tapar, t)
    return _COMENTARIO.sub(lambda m: m.group(1) + " " * (len(m.group(0)) - len(m.group(1))), t)


# ------------------------------------------------------------------ entornos
@dataclass
class Entorno:
    nombre: str
    a: int                 # inicio de \begin
    a2: int                # fin de \begin{…}
    b: int = -1            # inicio de \end (−1: sin cerrar)
    b2: int = -1


def entornos(texto: str) -> tuple[list[Entorno], list[Entorno], list[tuple[str, int]]]:
    """(cerrados, sin cerrar, \\end sin su \\begin). Un `\\end` que no casa con el último abierto cierra el más cercano
    de su nombre y deja sin cerrar los de dentro."""
    pila: list[Entorno] = []
    cerrados, sueltos, abiertos = [], [], []
    for m in _ENTORNO.finditer(enmascarar(texto)):
        nombre = m[2].strip()
        if m[1] == "begin":
            pila.append(Entorno(nombre, m.start(), m.end()))
            continue
        k = next((k for k in range(len(pila) - 1, -1, -1) if pila[k].nombre == nombre), -1)
        if k < 0:
            sueltos.append((nombre, m.start()))
            continue
        abiertos += pila[k + 1:]
        e = pila[k]
        del pila[k:]
        e.b, e.b2 = m.start(), m.end()
        cerrados.append(e)
    return cerrados, sorted(abiertos + pila, key=lambda e: e.a), sueltos


def entorno_en(texto: str, i: int, nombres: tuple[str, ...] = ()) -> Entorno | None:
    """El entorno más interior que contiene la posición (también sobre su \\begin o su \\end)."""
    dentro = [e for e in entornos(texto)[0] if e.a <= i <= e.b2 and (not nombres or e.nombre in nombres)]
    return max(dentro, key=lambda e: e.a, default=None)


def entorno_cerrar(t, i, f, arg=""):
    """Escribe el \\end del último entorno que sigue abierto antes del cursor (o el cierre de la última llave)."""
    antes = enmascarar(t[:i])
    abiertos = entornos(t[:i])[1]
    a = abiertos[-1].a if abiertos else -1
    pila = []
    for m in re.finditer(r"\\.|[{}]", antes, re.S):
        if m[0] == "{":
            pila.append(m.start())
        elif m[0] == "}" and pila:
            pila.pop()
    if pila and pila[-1] > a:
        return t[:i] + "}" + t[f:], i + 1, i + 1
    if a < 0:
        return None
    e = abiertos[-1]
    sangria = re.match(r"[ \t]*", t[t.rfind("\n", 0, e.a) + 1:]).group(0)
    linea = t[t.rfind("\n", 0, i) + 1:i]
    if linea.strip():
        cierre = "\n" + sangria + f"\\end{{{e.nombre}}}"
        return t[:i] + cierre + t[f:], i + len(cierre), i + len(cierre)
    ini = i - len(linea)
    cierre = sangria + f"\\end{{{e.nombre}}}"
    return t[:ini] + cierre + t[f:], ini + len(cierre), ini + len(cierre)


def entorno_renombrar(t, i, f, arg=""):
    """Cambia el nombre en \\begin y en \\end a la vez."""
    e, nuevo = entorno_en(t, i), arg.strip()
    if e is None or not nuevo or nuevo == e.nombre:
        return None
    s = t[:e.a] + f"\\begin{{{nuevo}}}" + t[e.a2:e.b] + f"\\end{{{nuevo}}}" + t[e.b2:]
    d = len(f"\\begin{{{nuevo}}}") - (e.a2 - e.a)
    p = i + d if i >= e.a2 else min(i, e.a + len(f"\\begin{{{nuevo}}}"))
    return s, p, p


def entorno_estrella(t, i, f, arg=""):
    e = entorno_en(t, i)
    if e is None:
        return None
    return entorno_renombrar(t, i, f, e.nombre[:-1] if e.nombre.endswith("*") else e.nombre + "*")


def entorno_quitar(t, i, f, arg=""):
    """Quita \\begin y \\end del entorno del cursor y deja su contenido (la línea entera si no había nada más)."""
    e = entorno_en(t, i)
    if e is None:
        return None

    def linea(a, b):
        la = t.rfind("\n", 0, a) + 1
        lb = t.find("\n", b)
        lb = len(t) if lb < 0 else lb
        return (la, min(lb + 1, len(t))) if not t[la:a].strip() and not t[b:lb].strip() else (a, b)
    a, a2 = linea(e.a, e.a2)
    b, b2 = linea(e.b, e.b2)
    p = max(a, min(i, b) - (a2 - a)) if i >= a2 else a
    return t[:a] + t[a2:b] + t[b2:], p, p


def entorno_elegir(t, i, f, arg=""):
    """El contenido del entorno; si ya estaba elegido (o con `fuera`), el entorno entero; y luego el que lo contiene."""
    for e in sorted((e for e in entornos(t)[0] if e.a <= i and f <= e.b2), key=lambda e: -e.a):
        if arg != "fuera" and e.a2 <= i and f <= e.b and (i, f) != (e.a2, e.b):
            return t, e.a2, e.b
        if (i, f) != (e.a, e.b2):
            return t, e.a, e.b2
    return None


def entorno_ir(t, i, f, arg=""):
    """Del \\begin al \\end y al revés."""
    e = entorno_en(t, i)
    if e is None:
        return None
    p = e.a if i >= e.b else e.b
    return t, p, p


def orden_quitar(t, i, f, arg=""):
    """`\\emph{algo}` → `algo`: quita la orden que contiene (o empieza en) el cursor y deja su último argumento."""
    mejor = None
    for m in re.finditer(r"\\[A-Za-z@]+\*?", t):
        if m.start() > i:
            break
        p, args = m.end(), []
        while p < len(t) and t[p] in "[{":
            q = _fin_grupo(t, p)
            if q < 0:
                break
            if t[p] == "{":
                args.append((p + 1, q))
            p = q + 1
        if args and m.start() <= i <= p and m[0] not in ("\\begin", "\\end"):
            mejor = (m.start(), p, args[-1])
    if mejor is None:
        return None
    a, b, (x, y) = mejor
    c = max(a, min(i, y) - (x - a)) if i > x else a
    return t[:a] + t[x:y] + t[b:], c, c


def _fin_grupo(t: str, p: int) -> int:
    abre, cierra = t[p], {"{": "}", "[": "]"}[t[p]]
    n, llaves = 0, 0
    q = p
    while q < len(t):
        c = t[q]
        if c == "\\":
            q += 2
            continue
        if abre == "[" and c in "{}":
            llaves += 1 if c == "{" else -1
        elif c == abre and (abre == "{" or not llaves):
            n += 1
        elif c == cierra and (abre == "{" or not llaves):
            n -= 1
            if n == 0:
                return q
        q += 1
    return -1


def nueva_linea(t, i, f, arg=""):
    """Intro tras un `\\begin{…}` que nadie cierra: escribe también su `\\end` y deja el cursor dentro, con sangría."""
    from gui_comun.edicion import nueva_linea as comun
    if i == f:
        a = t.rfind("\n", 0, i) + 1
        linea = t[a:i]
        m = re.search(r"\\begin\s*\{([^{}]+)\}(?:\s*(?:\[[^\]\n]*\]|\{(?:[^{}\n]|\{[^{}\n]*\})*\}))*\s*$", linea)
        resto = t[i:t.find("\n", i) if t.find("\n", i) >= 0 else len(t)]
        if m and not resto.strip() and any(e.a == a + m.start() for e in entornos(t)[1]):
            s = re.match(r"[ \t]*", linea).group(0)
            dentro = "\n" + s + "  " + ("\\item " if m[1] in ("itemize", "enumerate", "description") else "")
            return t[:i] + dentro + f"\n{s}\\end{{{m[1]}}}" + t[i:], i + len(dentro), i + len(dentro)
    return comun(t, i, f, arg)


# ------------------------------------------------------------------ tablas
@dataclass
class Fila:
    antes: str             # reglas y saltos antes de la primera celda (\hline, \midrule…)
    celdas: list[str]
    fin: str               # `\\`, `\\[2pt]`… o "" en la última
    a: int = 0             # posición en el texto
    celdas_a: list[int] = field(default_factory=list)


@dataclass
class Tabla:
    entorno: Entorno
    columnas: str          # la especificación («lrr»), "" si el entorno no lleva
    col_a: int             # dónde empieza y acaba la especificación en el texto
    col_b: int
    cuerpo_a: int
    cuerpo_b: int
    filas: list[Fila]


_REGLAS = re.compile(r"(?:\s|\\(?:hline|toprule|midrule|bottomrule|endhead|endfirsthead|endfoot|endlastfoot|addlinespace)(?![A-Za-z])(?:\[[^\]]*\])?"
                     r"|\\(?:cline|cmidrule)(?:\([^)]*\))?\s*\{[^}]*\}|\\(?:rowcolor|caption|label)(?:\[[^\]]*\])?\{[^{}]*\})*")
_MULTI = re.compile(r"(\s*\\multicolumn\s*\{\s*)(\d+)(\s*\})")


def _espacio(celda: str) -> int:
    m = _MULTI.match(celda)
    return int(m[2]) if m else 1


def tabla_en(t: str, i: int) -> Tabla | None:
    e = entorno_en(t, i, TABLAS)
    if e is None:
        return None
    mascara = enmascarar(t)
    p = e.a2
    col = (p, p)
    if e.nombre in CON_COLUMNAS or e.nombre in ("alignat", "alignat*"):
        saltar = 1 if e.nombre in _ANCHO_ANTES else 0
        while p < e.b:
            while p < e.b and mascara[p].isspace():
                p += 1
            if mascara[p] == "[":
                p = _fin_grupo(mascara, p) + 1
            elif mascara[p] == "{":
                q = _fin_grupo(mascara, p)
                if q < 0:
                    return None
                if not saltar:
                    col = (p + 1, q)
                    p = q + 1
                    break
                saltar -= 1
                p = q + 1
            else:
                break
    filas, celda_a, celdas, celdas_a, fila_a, q, llaves, dentro = [], p, [], [], p, p, 0, 0

    def cerrar(fin_celda: int, fin: str) -> None:
        nonlocal celdas, celdas_a
        celdas.append(t[celda_a:fin_celda])
        celdas_a.append(celda_a)
        antes = _REGLAS.match(mascara[fila_a:fila_a + len(celdas[0])]).group(0) if celdas else ""
        k = len(antes)
        filas.append(Fila(t[fila_a:fila_a + k], [celdas[0][k:]] + celdas[1:], fin, fila_a, [celdas_a[0] + k] + celdas_a[1:]))
        celdas, celdas_a = [], []
    while q < e.b:
        c = mascara[q]
        if c == "\\":
            m = _ENTORNO.match(mascara, q)
            if m:
                dentro += 1 if m[1] == "begin" else -1
                q = m.end()
                continue
            if mascara[q + 1:q + 2] == "\\" and not llaves and not dentro:
                m = re.compile(r"\\\\\*?(?:\[[^\]\n]*\])?").match(mascara, q)
                cerrar(q, t[q:m.end()])
                q = fila_a = celda_a = m.end()
                continue
            q += 2
            continue
        if c == "{":
            llaves += 1
        elif c == "}":
            llaves -= 1
        elif c == "&" and not llaves and not dentro:
            celdas.append(t[celda_a:q])
            celdas_a.append(celda_a)
            celda_a = q + 1
        q += 1
    cerrar(e.b, "")
    return Tabla(e, t[col[0]:col[1]], col[0], col[1], p, e.b, filas)


def _es_cola(fila: Fila) -> bool:
    """El resto tras el último `\\\\`: solo reglas y espacios, no es una fila."""
    return not fila.fin and len(fila.celdas) == 1 and not fila.celdas[0].strip()


def columnas_de(spec: str) -> list[str]:
    """«|l|r@{ }p{3cm}|» → ["|l|", "r@{ }", "p{3cm}|"]: cada columna con lo que la acompaña; `*{3}{c}` se desarrolla."""
    def desarrollar(s):
        while True:
            m = re.search(r"\*\s*\{\s*(\d+)\s*\}\s*(?=\{)", s)
            if not m:
                return s
            q = _fin_grupo(s, m.end())
            if q < 0:
                return s
            s = s[:m.start()] + s[m.end() + 1:q] * int(m[1]) + s[q + 1:]
    s, p, salida, pendiente = desarrollar(spec), 0, [], ""
    while p < len(s):
        c = s[p]
        q = p + 1
        if c in "@!><":
            while q < len(s) and s[q].isspace():
                q += 1
            q = (_fin_grupo(s, q) + 1 if q < len(s) and s[q] == "{" else q) or len(s)
            trozo = s[p:q]
            if c == ">" or not salida:
                pendiente += trozo
            else:
                salida[-1] += trozo
        elif c == "|" or c.isspace():
            if salida and not pendiente:
                salida[-1] += c
            else:
                pendiente += c
        else:
            while q < len(s) and s[q] in "{[":
                q = (_fin_grupo(s, q) + 1) or len(s)
            salida.append(pendiente + s[p:q])
            pendiente = ""
        p = q
    if pendiente:
        if salida:
            salida[-1] += pendiente
        else:
            salida.append(pendiente)
    return salida


def _lugar(tabla: Tabla, i: int) -> tuple[int, int]:
    """(fila, columna lógica) de la posición; la columna cuenta los \\multicolumn."""
    reales = [k for k, x in enumerate(tabla.filas) if not _es_cola(x)]
    if not reales:
        return 0, 0
    k = max((k for k in reales if tabla.filas[k].a <= i), default=reales[0])
    fila = tabla.filas[k]
    c = 0
    for n, a in enumerate(fila.celdas_a[1:], start=0):
        if i < a:
            break
        c += _espacio(fila.celdas[n])
    return k, c


def _escribir(t: str, tabla: Tabla, columnas: list[str] | None = None) -> str:
    cuerpo = "".join(f.antes + "&".join(f.celdas) + f.fin for f in tabla.filas)
    spec = tabla.columnas if columnas is None else "".join(columnas)
    return t[:tabla.col_a] + spec + t[tabla.col_b:tabla.cuerpo_a] + cuerpo + t[tabla.cuerpo_b:]


def _n_columnas(tabla: Tabla) -> int:
    n = len(columnas_de(tabla.columnas)) if tabla.columnas.strip() and tabla.entorno.nombre in CON_COLUMNAS else 0
    return max([n] + [sum(map(_espacio, f.celdas)) for f in tabla.filas if not _es_cola(f)])


def _ir(t: str, i: int, fila: int, col: int):
    """La posición de la celda (fila, columna) en el texto nuevo."""
    tabla = tabla_en(t, i)
    if tabla is None or not tabla.filas:
        return t, i, i
    f = tabla.filas[max(0, min(fila, len(tabla.filas) - 1))]
    c = 0
    for n, celda in enumerate(f.celdas):
        if c + _espacio(celda) > col or n == len(f.celdas) - 1:
            p = f.celdas_a[n] + (len(celda) - len(celda.lstrip()) if celda.strip() else min(1, len(celda)))
            return t, p, p
        c += _espacio(celda)
    return t, i, i


def fila_anadir(t, i, f, arg=""):
    """Una fila vacía debajo de la del cursor (con `arriba`, encima)."""
    tabla = tabla_en(t, i)
    if tabla is None:
        return None
    k, c = _lugar(tabla, i)
    n = _n_columnas(tabla)
    base = tabla.filas[k]
    antes = base.antes if base.antes.strip() == "" else "\n  "
    sangria = re.search(r"\n[ \t]*$", base.antes)
    antes = sangria.group(0) if sangria else (antes if "\n" in antes else "\n  ")
    nueva = Fila(antes, [" "] * n if n > 1 else [""], "\\\\")
    if arg == "arriba":
        nueva.antes, base.antes = base.antes, antes
        tabla.filas.insert(k, nueva)
    else:
        if not base.fin:                                   # la última no tenía `\\`: ahora sí, y su salto final pasa a la nueva
            cola = re.search(r"\s*$", base.celdas[-1]).group(0)
            base.celdas[-1] = base.celdas[-1].rstrip() + " "
            base.fin, nueva.fin = "\\\\", "\\\\" + cola
        tabla.filas.insert(k + 1, nueva)
        k += 1
    nueva.celdas = [" "] + ["  "] * (n - 2) + [" "] if n > 1 else [" "]
    return _ir(_escribir(t, tabla), tabla.entorno.a + 1, k, 0)


def fila_quitar(t, i, f, arg=""):
    tabla = tabla_en(t, i)
    if tabla is None or sum(not _es_cola(x) for x in tabla.filas) < 2:
        return None
    k, c = _lugar(tabla, i)
    fila = tabla.filas.pop(k)
    if re.search(r"\\", fila.antes) and k < len(tabla.filas):      # las reglas de encima (\midrule) se quedan
        tabla.filas[k].antes = fila.antes.rstrip() + tabla.filas[k].antes
    ultima = max(n for n, x in enumerate(tabla.filas) if not _es_cola(x))
    return _ir(_escribir(t, tabla), tabla.entorno.a + 1, min(k, ultima), c)


def fila_duplicar(t, i, f, arg=""):
    tabla = tabla_en(t, i)
    if tabla is None:
        return None
    k, c = _lugar(tabla, i)
    base = tabla.filas[k]
    r = fila_anadir(t, i, f)
    otra = tabla_en(r[0], tabla.entorno.a + 1)
    otra.filas[k + 1].celdas = [x.rstrip() + " " if n == len(base.celdas) - 1 else x for n, x in enumerate(base.celdas)]
    return _ir(_escribir(r[0], otra), tabla.entorno.a + 1, k + 1, c)


def columna_anadir(t, i, f, arg=""):
    """Una columna a la derecha de la del cursor (con `izquierda`, a su izquierda), también en la especificación."""
    tabla = tabla_en(t, i)
    if tabla is None:
        return None
    k, c = _lugar(tabla, i)
    donde = c if arg == "izquierda" else c + 1
    for fila in tabla.filas:
        if _es_cola(fila):
            continue
        n = 0
        for j, celda in enumerate(fila.celdas):
            ancho = _espacio(celda)
            if n < donde < n + ancho:                       # dentro de un \multicolumn: abarca una más
                fila.celdas[j] = _MULTI.sub(lambda m: f"{m[1]}{int(m[2]) + 1}{m[3]}", celda, count=1)
                break
            if n == donde:
                fila.celdas.insert(j, "  " if j else " ")
                break
            n += ancho
        else:
            if n == donde:
                cola = re.search(r"\s*$", fila.celdas[-1]).group(0)
                fila.celdas[-1] = fila.celdas[-1].rstrip() + " "
                fila.celdas.append(" " + (cola if "\n" in cola else " "))
    spec = None
    if tabla.entorno.nombre in CON_COLUMNAS:
        spec = columnas_de(tabla.columnas)
        letra = re.search(r"[lcrX]", spec[min(c, len(spec) - 1)]) if spec else None
        spec.insert(min(donde, len(spec)), letra.group(0) if letra else "l")
    return _ir(_escribir(t, tabla, spec), tabla.entorno.a + 1, k, donde)


def columna_quitar(t, i, f, arg=""):
    tabla = tabla_en(t, i)
    if tabla is None or _n_columnas(tabla) < 2:
        return None
    k, c = _lugar(tabla, i)
    for fila in tabla.filas:
        if _es_cola(fila):
            continue
        n = 0
        for j, celda in enumerate(fila.celdas):
            ancho = _espacio(celda)
            if n <= c < n + ancho:
                if ancho > 1:
                    fila.celdas[j] = _MULTI.sub(lambda m: f"{m[1]}{int(m[2]) - 1}{m[3]}", celda, count=1)
                elif len(fila.celdas) > 1:
                    cola = re.search(r"\s*$", celda).group(0)
                    fila.celdas.pop(j)
                    if j == 0:                                 # la nueva primera ya tiene la sangría de la fila
                        fila.celdas[0] = fila.celdas[0].lstrip()
                    if j == len(fila.celdas):
                        fila.celdas[-1] = fila.celdas[-1].rstrip() + (cola if "\n" in cola else " ")
                else:
                    fila.celdas[j] = " "
                break
            n += ancho
    spec = None
    if tabla.entorno.nombre in CON_COLUMNAS:
        spec = columnas_de(tabla.columnas)
        if c < len(spec):
            spec.pop(c)
    return _ir(_escribir(t, tabla, spec), tabla.entorno.a + 1, k, max(0, min(c, _n_columnas(tabla) - 1)))


def columna_mover(t, i, f, arg="1"):
    """Cambia la columna del cursor con la vecina (1: derecha; −1: izquierda). Con un \\multicolumn de por medio, nada."""
    tabla = tabla_en(t, i)
    if tabla is None:
        return None
    k, c = _lugar(tabla, i)
    d = c + int(arg or 1)
    n = _n_columnas(tabla)
    if not 0 <= d < n or any(_espacio(x) > 1 for fila in tabla.filas for x in fila.celdas):
        return None
    for fila in tabla.filas:
        if len(fila.celdas) > max(c, d):
            x, y = fila.celdas[c], fila.celdas[d]
            bx, by = re.fullmatch(r"(\s*)(.*?)(\s*)", x, re.S), re.fullmatch(r"(\s*)(.*?)(\s*)", y, re.S)
            fila.celdas[c], fila.celdas[d] = bx[1] + by[2] + bx[3], by[1] + bx[2] + by[3]
    spec = None
    if tabla.entorno.nombre in CON_COLUMNAS:
        spec = columnas_de(tabla.columnas)
        if max(c, d) < len(spec):
            spec[c], spec[d] = spec[d], spec[c]
    return _ir(_escribir(t, tabla, spec), tabla.entorno.a + 1, k, d)


def tabla_alinear(t, i, f, arg=""):
    """Los `&` en columna, con las celdas rellenas a la misma anchura (las cifras a la derecha si la columna es r o S)."""
    tabla = tabla_en(t, i)
    if tabla is None:
        return None
    k, c = _lugar(tabla, i)
    tipos = [re.sub(r"[@!><]\{.*?\}|[|\s]", "", x)[:1] for x in columnas_de(tabla.columnas)] if tabla.entorno.nombre in CON_COLUMNAS else []
    filas = [x for x in tabla.filas if not _es_cola(x)]
    simples = [x for x in filas if len(x.celdas) > 1 and all(_espacio(z) == 1 and "\n" not in z.strip() for z in x.celdas)]
    if not simples:
        return None
    n = max(len(x.celdas) for x in simples)
    anchos = [max((len(x.celdas[j].strip()) for x in simples if j < len(x.celdas)), default=0) for j in range(n)]
    for x in filas:
        if x not in simples:
            continue
        cola = re.search(r"\s*$", x.celdas[-1]).group(0)
        nuevas = []
        for j, celda in enumerate(x.celdas):
            s = celda.strip()
            nuevas.append(s.rjust(anchos[j]) if j < len(tipos) and tipos[j] in ("r", "S") else s.ljust(anchos[j]))
        x.celdas = [nuevas[0] + " "] + [f" {s} " for s in nuevas[1:]]
        if not x.fin:
            x.celdas[-1] = x.celdas[-1].rstrip() + cola
    return _ir(_escribir(t, tabla), tabla.entorno.a + 1, k, c)


def tabla_regla(t, i, f, arg="\\midrule"):
    """Pone la regla `arg` debajo de la fila del cursor o, si ya está ahí, la quita."""
    tabla = tabla_en(t, i)
    if tabla is None:
        return None
    k, c = _lugar(tabla, i)
    if k + 1 >= len(tabla.filas) or not tabla.filas[k].fin:
        return None
    sig = tabla.filas[k + 1]
    sin = re.sub(r"\s*" + re.escape(arg) + r"(?![A-Za-z])", "", sig.antes, count=1)
    if sin != sig.antes:
        sig.antes = sin
    else:
        m = re.search(r"\n[ \t]*$", tabla.filas[k].antes)
        sig.antes = (m.group(0) if m else "\n") + arg + sig.antes
    return _ir(_escribir(t, tabla), tabla.entorno.a + 1, k, c)


# ------------------------------------------------------- texto, etiquetas, bibliografía
_ESPECIALES = {"\\": "\\textbackslash{}", "{": "\\{", "}": "\\}", "$": "\\$", "&": "\\&", "#": "\\#", "%": "\\%", "_": "\\_",
               "^": "\\textasciicircum{}", "~": "\\textasciitilde{}", "“": "``", "”": "''", "…": "\\ldots{}", "\u00a0": "~"}


def escapar(s: str) -> str:
    return "".join(_ESPECIALES.get(c, c) for c in s)


def pegar_escapado(t, i, f, arg=""):
    """Pega `arg` (texto corriente) con los caracteres especiales de LaTeX escapados."""
    if not arg:
        return None
    s = escapar(arg.replace("\r\n", "\n"))
    return t[:i] + s + t[f:], i + len(s), i + len(s)


def escapar_seleccion(t, i, f, arg=""):
    s = escapar(t[i:f])
    return None if s == t[i:f] else (t[:i] + s + t[f:], i, i + len(s))


def patron_etiqueta(nombre: str) -> re.Pattern:
    """Cada uso de una etiqueta: su \\label y las órdenes que la citan (también en listas «a,b» y \\hyperref[…])."""
    n = re.escape(nombre)
    return re.compile(rf"(\\(?:{ORDENES_ETIQUETA})\*?\s*(?:\{{|\[)(?:[^{{}}\[\]]*,)?\s*)({n})(?=\s*[,}}\]])")


def renombrar_etiqueta(t, i, f, arg=""):
    """`arg` = «vieja⇥nueva»: en su \\label y en todas sus referencias (los comentarios no se tocan)."""
    vieja, _, nueva = arg.partition("\t")
    if not vieja or not nueva or vieja == nueva:
        return None
    pos = [m.start(2) for m in patron_etiqueta(vieja).finditer(enmascarar(t))]
    if not pos:
        return None
    s = t
    for p in reversed(pos):
        s = s[:p] + nueva + s[p + len(vieja):]
    q = i + sum(len(nueva) - len(vieja) for p in pos if p < i)
    return s, q, q


def bib_limpiar(t, i, f, arg=""):
    """Quita de un .bib los campos vacíos (`doi = {},`), como «Clean» de TeXstudio."""
    s = re.sub(r"^[ \t]*[\w\-]+[ \t]*=[ \t]*(?:\{\s*\}|\"\s*\")[ \t]*,?[ \t]*\n", "", t, flags=re.M)
    if s == t:
        return None
    p = min(i, len(s))
    return s, p, p


_EN_CURSOR = re.compile(r"\\(?P<orden>[A-Za-z]+)\*?\s*(?:\[[^\]\n]*\]\s*){0,2}\{(?P<args>[^{}]*)\}")


def en_cursor(texto: str, i: int) -> dict:
    """Qué hay en el cursor: {tipo: etiqueta · cita · archivo · paquete · clase · orden · "", valor, orden}."""
    from latex_app import estructura as es
    a = texto.rfind("\n", 0, i) + 1
    b = texto.find("\n", i)
    linea = texto[a:len(texto) if b < 0 else b]
    c = i - a
    for m in _EN_CURSOR.finditer(linea):
        if not m.start() <= c <= m.end():
            continue
        k = m.start("args")
        valor = ""
        for trozo in m["args"].split(","):
            if c <= k + len(trozo) or not valor:
                valor = trozo.strip()
            if c <= k + len(trozo):
                break
            k += len(trozo) + 1
        o = m["orden"]
        tipo = ("etiqueta" if o == "label" or o in es.ORDENES_REF else "cita" if o in es.ORDENES_CITA else
                {"tex": "archivo", "tex_sin": "archivo", "bib": "archivo", "bib_sin": "archivo", "imagen": "archivo", "paquete": "paquete",
                 "clase": "clase"}.get(es.ARGUMENTOS.get(o, ""), ""))
        if tipo:
            return {"tipo": tipo, "valor": valor, "orden": o}
    m = next((m for m in re.finditer(r"\\([A-Za-z@]+)", linea) if m.start() <= c <= m.end()), None)
    return {"tipo": "orden", "valor": m[1], "orden": m[1]} if m else {"tipo": "", "valor": "", "orden": ""}


# órdenes cuyo argumento no es prosa
_SIN_PROSA = re.compile(r"\\(?:label|ref|eqref|pageref|autoref|[cC]ref|nameref|\w*[cC]ite\w*|includegraphics|input|include|subfile|usepackage|RequirePackage"
                        r"|documentclass|bibliography|bibliographystyle|addbibresource|begin|end|url|vspace|hspace|setlength|newcommand|renewcommand)"
                        r"\*?\s*(?:\[[^\]]*\]\s*)*(?:\{[^{}]*\})?")


def prosa(texto: str) -> str:
    """El texto sin marcado, del mismo largo (lo quitado son espacios): para contar palabras y hallar repeticiones."""
    t = enmascarar(texto)
    m = re.search(r"\\begin\s*\{document\}", t)
    if m:
        t = re.sub(r"[^\n]", " ", t[:m.end()]) + t[m.end():]
    t = re.sub(r"\$\$.*?\$\$|(?<!\\)\$[^$\n]*\$|\\\(.*?\\\)|\\\[.*?\\\]", _tapar, t, flags=re.S)
    t = re.sub(r"\\begin\s*\{(equation|align|gather|multline|eqnarray|displaymath|math|tikzpicture)(\*?)\}.*?\\end\s*\{\1\2\}", _tapar, t, flags=re.S)
    t = _SIN_PROSA.sub(_tapar, t)
    t = re.sub(r"\\[A-Za-z@]+\*?(?:\[[^\]\n]*\])?|\\.", _tapar, t)
    return re.sub(r"[{}~&^_#]", " ", t)


def magico(t, i, f, arg=""):
    """Pone (o cambia) un comentario mágico en la primera línea: `arg` = «program⇥lualatex» o «root⇥../principal.tex»."""
    clave, _, valor = arg.partition("\t")
    linea = f"% !TEX {clave} = {valor}"
    m = re.search(rf"^%\s*!TE?X\s+(?:TS-)?{re.escape(clave)}\s*=.*$", "\n".join(t.split("\n")[:5]), re.M | re.I)
    s = t[:m.start()] + linea + t[m.end():] if m else linea + "\n" + t
    if s == t:
        return None
    p = max(0, i + len(s) - len(t))
    return s, p, p


OPERACIONES = {
    "magico": magico,
    "entorno.cerrar": entorno_cerrar, "entorno.renombrar": entorno_renombrar, "entorno.estrella": entorno_estrella,
    "entorno.quitar": entorno_quitar, "entorno.elegir": entorno_elegir, "entorno.ir": entorno_ir, "orden.quitar": orden_quitar,
    "fila.anadir": fila_anadir, "fila.quitar": fila_quitar, "fila.duplicar": fila_duplicar, "columna.anadir": columna_anadir,
    "columna.quitar": columna_quitar, "columna.mover": columna_mover, "tabla.alinear": tabla_alinear, "tabla.regla": tabla_regla,
    "pegar.escapado": pegar_escapado, "escapar": escapar_seleccion, "etiqueta.renombrar": renombrar_etiqueta, "bib.limpiar": bib_limpiar,
}

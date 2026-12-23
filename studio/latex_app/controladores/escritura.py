"""latex_app/controladores/escritura.py — las ayudas de escritura que necesitan conocer el proyecto (4.0; decisiones §1.30):
la comprobación mientras se escribe, ir a la definición (de una etiqueta, una cita, un archivo), los usos y el cambio de
nombre de una etiqueta, la documentación de un paquete (`texdoc`) y la vista previa de la selección. Nada escribe en las
fuentes: los cambios se piden al editor (`operar_en`), que los aplica sin guardar.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from gui_comun.qt import QImage, QObject, Property, Signal, Slot, QTransform
from gui_comun.edicion import _de_u16

from latex_app import comprobacion, edicion_latex, vista_previa


def recortar_blanco(img: QImage, margen: int = 16) -> QImage:
    """La página sin sus márgenes en blanco (la vacía, tal cual)."""
    def bandas(im: QImage) -> tuple[int, int] | None:
        im = im.convertToFormat(QImage.Format.Format_Grayscale8)
        ancho, paso, datos = im.width(), im.bytesPerLine(), bytes(im.constBits())
        blanca = b"\xff" * ancho
        llenas = [y for y in range(im.height()) if datos[y * paso:y * paso + ancho] != blanca]
        return (llenas[0], llenas[-1]) if llenas else None
    filas, columnas = bandas(img), bandas(img.transformed(QTransform().rotate(90)))
    if filas is None or columnas is None:
        return img
    x1, x2 = columnas                                     # girada 90°: la fila y es la columna x de la original
    a, b = max(0, x1 - margen), min(img.width() - 1, x2 + margen)
    c, d = max(0, filas[0] - margen), min(img.height() - 1, filas[1] + margen)
    return img.copy(a, c, b - a + 1, d - c + 1)


class EscrituraLatex(QObject):
    aviso = Signal(str, str)
    previaCambiada = Signal()

    def __init__(self, proyectos, tareas, consola, ajustes, cache: Path, parent=None):
        super().__init__(parent)
        self.proyectos, self.tareas, self.consola, self.ajustes = proyectos, tareas, consola, ajustes
        self._cache = Path(cache)
        self._previa = {"estado": "", "imagen": "", "error": ""}
        self._pedida = 0

    # ------------------------------------------------------------- lo que se sabe del proyecto
    def _es_del_proyecto(self, ruta: str) -> bool:
        p = self.proyectos.proyecto_abierto()
        return p is not None and ruta in p.fuentes()

    def _tex(self) -> list[str]:
        p = self.proyectos.proyecto_abierto()
        return [f for f in p.fuentes() if f.endswith(".tex")] if p else []

    def archivos(self) -> list[tuple[str, str]]:
        """Dónde busca «Buscar en todo el proyecto»: sus .tex, sus .bib y su configuración."""
        p = self.proyectos.proyecto_abierto()
        if p is None:
            return []
        rutas = list(dict.fromkeys([*p.fuentes(), *p.bibs, *p.configuracion]))
        base = Path(p.carpeta)
        return [(r, str(Path(r).relative_to(base)) if Path(r).is_relative_to(base) else r) for r in rutas if Path(r).is_file()]

    def _carpetas(self, ruta: str) -> list[str]:
        p = self.proyectos.proyecto_abierto()
        return list(dict.fromkeys(([p.carpeta] if p else []) + [str(Path(ruta).parent)]))

    def comprobar(self, ruta: str, texto: str) -> list[dict]:
        if not ruta.endswith((".tex", ".ltx")):
            return []
        if not self._es_del_proyecto(ruta):                    # suelto: solo la sintaxis, sin saber qué hay fuera
            return comprobacion.comprobar(texto)
        etiquetas, claves = self.proyectos.etiquetas_todas(), {c["nombre"] for c in self.proyectos.claves_todas()}
        otras = {e["nombre"] for e in etiquetas if e["archivo"] != ruta}
        p = self.proyectos.proyecto_abierto()
        # las citas, solo con .bib a la vista: las órdenes del marco pueden traerlas de otra parte
        return comprobacion.comprobar(texto, etiquetas=otras, claves=claves if p.bibs and claves else None, carpetas=self._carpetas(ruta),
                                      ajenas=otras)

    # ------------------------------------------------------------- ir a la definición
    def _archivo(self, ruta: str, valor: str) -> str:
        for c in self._carpetas(ruta):
            for ext in ("", ".tex", ".bib"):
                f = Path(c) / (valor + ext)
                if f.is_file():
                    return str(f)
        return ""

    @Slot(str, str, int, result="QVariantMap")
    def definicion(self, ruta: str, texto: str, posicion: int) -> dict:
        """A dónde lleva lo que hay en el cursor: {archivo, linea}, {documentacion} o {} con su aviso."""
        q = edicion_latex.en_cursor(texto, _de_u16(texto, posicion))
        tipo, valor = q["tipo"], q["valor"]
        if tipo == "etiqueta":
            pos = re.search(r"\\label\s*\{\s*" + re.escape(valor) + r"\s*\}", edicion_latex.enmascarar(texto))
            if pos:
                return {"archivo": ruta, "linea": texto.count("\n", 0, pos.start()) + 1}
            e = next((e for e in self.proyectos.etiquetas_todas() if e["nombre"] == valor), None)
        elif tipo == "cita":
            e = next((c for c in self.proyectos.claves_todas() if c["nombre"] == valor), None)
        elif tipo == "archivo":
            f = self._archivo(ruta, valor)
            if f and f.endswith((".tex", ".bib", ".sty", ".cls")):
                return {"archivo": f, "linea": 1}
            if f:
                return {"abrir": f}
            e = None
        elif tipo in ("paquete", "clase"):
            return {"documentacion": valor}
        elif tipo == "orden":
            patron = re.compile(r"\\(?:(?:re)?newcommand|providecommand|DeclareMathOperator|NewDocumentCommand|def)\*?\s*\{?\\" + re.escape(valor) + r"(?![A-Za-z@])")
            for r in dict.fromkeys([ruta, *self._tex()]):
                t = texto if r == ruta else self._leer(r)
                m = patron.search(edicion_latex.enmascarar(t))
                if m:
                    return {"archivo": r, "linea": t.count("\n", 0, m.start()) + 1}
            self.aviso.emit(f"\\{valor} no se define en este proyecto: es de LaTeX o de un paquete.", "informacion")
            return {}
        else:
            self.aviso.emit("Pon el cursor en una referencia, una cita, un archivo, un paquete o una orden.", "informacion")
            return {}
        if e is None:
            self.aviso.emit(f"No se encuentra «{valor}» en el proyecto.", "aviso")
            return {}
        return {"archivo": e["archivo"], "linea": e["linea"]}

    @staticmethod
    def _leer(ruta: str) -> str:
        try:
            return Path(ruta).read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""

    @Slot(str, int, result="QVariantMap")
    def enCursor(self, texto: str, posicion: int) -> dict:
        """{tipo, valor, patron}: `patron`, la expresión regular de sus usos (para el panel de búsqueda)."""
        q = edicion_latex.en_cursor(texto, _de_u16(texto, posicion))
        patron = ""
        if q["tipo"] == "etiqueta":
            patron = edicion_latex.patron_etiqueta(q["valor"]).pattern
        elif q["tipo"] == "cita":
            patron = r"\\\w*[cC]ite\w*\*?\s*(?:\[[^\]]*\]\s*)*\{[^{}]*(?<![\w:.\-])" + re.escape(q["valor"]) + r"(?![\w:.\-])"
        elif q["tipo"] == "orden":
            patron = r"\\" + re.escape(q["valor"]) + r"(?![A-Za-z@])"
        return {**q, "patron": patron}

    @Slot(str, result=str)
    def etiquetaLibre(self, nombre: str) -> str:
        """"" si el nombre vale para una etiqueta nueva; si no, por qué."""
        if not re.fullmatch(r"[^\s{}\\,%#~]+", nombre):
            return "Una etiqueta no lleva espacios, comas, llaves ni «\\», «%», «#», «~»."
        return f"Ya hay una etiqueta «{nombre}»." if any(e["nombre"] == nombre for e in self.proyectos.etiquetas_todas()) else ""

    @Property("QVariantList", constant=True)
    def entornos(self) -> list:
        from latex_app import estructura
        return list(estructura.ENTORNOS)

    @Slot(result="QVariantList")
    def fuentesTex(self) -> list:
        return self._tex()

    # ------------------------------------------------------------- documentación
    @Slot(str)
    def documentacion(self, paquete: str) -> None:
        """La documentación instalada del paquete (`texdoc`), en su visor."""
        paquete = paquete.strip()
        if not re.fullmatch(r"[A-Za-z0-9][\w.+-]*", paquete):
            self.aviso.emit("Escribe el nombre de un paquete.", "informacion")
            return
        if not shutil.which("texdoc"):
            self.aviso.emit("texdoc no está instalado (paquete texlive-base).", "error")
            return

        def buscar(*_a, **_k):
            r = subprocess.run(["texdoc", "-l", "-M", paquete], capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL)
            return next((c[3] for c in (linea.split("\t") for linea in r.stdout.splitlines()) if len(c) > 3 and Path(c[3]).is_file()), "")

        def listo(ruta):
            if not ruta:
                self.aviso.emit(f"No hay documentación instalada de «{paquete}» (en Debian y Ubuntu viene en los paquetes texlive-*-doc).", "aviso")
                return
            subprocess.Popen(["xdg-open", ruta], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            self.consola.registrar("info", f"Documentación de {paquete}: {ruta}")
        self.tareas.funcion(f"Documentación de {paquete}", buscar, al_terminar=listo, silenciosa=True, operacion="lectura")

    # ------------------------------------------------------------- vista previa de la selección
    previa = Property("QVariantMap", lambda self: self._previa, notify=previaCambiada)

    def _poner_previa(self, estado: str, imagen: str = "", error: str = "") -> None:
        self._previa = {"estado": estado, "imagen": imagen, "error": error}
        self.previaCambiada.emit()

    def compilar_trozo(self, trozo: str) -> dict:
        """{imagen} o {error}: el trabajo, sin interfaz (corre fuera del hilo de la ventana)."""
        p = self.proyectos.proyecto_abierto()
        if p is None:
            return {"error": "Abre un proyecto: la vista previa usa su preámbulo."}
        motor = p.motor if p.motor in ("lualatex", "xelatex", "pdflatex") else "lualatex"
        d = vista_previa.preparar(p.principal, trozo, self._cache, [*self.ajustes.rutasTex, *([p.marco] if p.marco else [])], motor)
        if "error" in d:
            return d
        png = Path(d["carpeta"]) / "previa.png"
        if png.is_file():                                     # el mismo trozo con el mismo preámbulo
            return {"imagen": str(png)}
        import os
        try:
            r = subprocess.run(d["argv"], cwd=d["carpeta"], env={**os.environ, **d["entorno"]}, capture_output=True, text=True, errors="replace",
                               timeout=vista_previa.PLAZO_S, stdin=subprocess.DEVNULL)
            if not Path(d["pdf"]).is_file() or r.returncode:
                return {"error": vista_previa.error_de(r.stdout) or "No se pudo compilar el trozo."}
            subprocess.run(["pdftoppm", "-png", "-r", "220", "-singlefile", d["pdf"], str(png.with_name("pagina"))], check=True, capture_output=True, timeout=30)
        except subprocess.TimeoutExpired:
            return {"error": f"Tardó más de {vista_previa.PLAZO_S} s y se detuvo."}
        except (OSError, subprocess.CalledProcessError) as e:
            return {"error": f"No se pudo compilar el trozo: {e}"}
        recortar_blanco(QImage(str(png.with_name("pagina.png")))).save(str(png))
        return {"imagen": str(png)}

    @Slot(str)
    def previsualizar(self, trozo: str) -> None:
        if not trozo.strip():
            self.aviso.emit("Elige una fórmula, una tabla o un párrafo.", "informacion")
            return
        self._pedida += 1
        turno = self._pedida
        self._poner_previa("compilando")

        def listo(r):
            if turno == self._pedida:                         # si pidió otra, esta ya no interesa
                self._poner_previa("lista" if r.get("imagen") else "error", r.get("imagen", ""), r.get("error", ""))
        self.tareas.funcion("Vista previa de la selección", lambda *_a, **_k: self.compilar_trozo(trozo), al_terminar=listo, silenciosa=True,
                            operacion="lectura", al_fallar=lambda e: listo({"error": str(e)}))

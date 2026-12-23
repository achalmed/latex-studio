"""test_escritura.py — las funciones de escritura de la 4.0 (decisiones §1.30): los menús, sus plantillas, la vista previa
y la ventana de verdad con el proyecto de muestra (definición, usos, etiqueta renombrada, búsqueda, comprobación)."""
import json
import shutil
from pathlib import Path

import pytest

from conftest import copiar_muestra, correr_python, entorno_gui, requiere_lualatex, requiere_sistema

from latex_app import edicion_latex as el
from latex_app import ordenes, vista_previa
from latex_app.comprobacion import comprobar


def filas(lista):
    for f in lista:
        if isinstance(f, tuple):
            yield from filas(f[1]) if len(f) == 2 else [f]


TODAS = [f for t in (ordenes.LATEX, ordenes.ENTORNO, ordenes.MATEMATICAS, ordenes.TABLAS, ordenes.CITAR, ordenes.ENTRADAS, ordenes.LIMPIAR_BIB) for f in filas(t)]


def test_las_ordenes_son_unicas_y_su_operacion_existe():
    from gui_comun.edicion import OPERACIONES
    nombres = [f[0] for f in TODAS]
    assert len(nombres) == len(set(nombres)) and len(nombres) > 140
    assert {f[4] for f in TODAS} <= set(OPERACIONES) | set(el.OPERACIONES)


@pytest.mark.parametrize("fila", [f for f in TODAS if f[4] in ("plantilla", "alternar") and not f[0].startswith("bib.")], ids=lambda f: f[0])
def test_cada_plantilla_deja_latex_que_casa(fila):
    """Con y sin algo elegido: nada de `%s` o `%|` sueltos y, si la plantilla está entera, ni llaves ni entornos abiertos."""
    from gui_comun.edicion import OPERACIONES
    for texto, i, f in (("", 0, 0), ("a xyz b", 2, 5)):
        t, a, b = OPERACIONES[fila[4]](texto, i, f, fila[5])
        assert "%|" not in t and "%s" not in t
        assert 0 <= a <= b <= len(t)
        if texto:
            assert "xyz" in t or "%s" not in fila[5]
        assert [h for h in comprobar(t) if h["nivel"] == "error"] == [], t


def test_los_fragmentos_casan():
    from gui_comun.edicion import plantilla
    assert all([h for h in comprobar(plantilla("", 0, 0, f["texto"])[0]) if h["nivel"] == "error"] == [] for f in ordenes.FRAGMENTOS)


def test_comentario_magico_se_pone_y_se_cambia():
    una = el.magico("a\n", 1, 1, "program\tlualatex")
    assert una[0] == "% !TEX program = lualatex\na\n" and una[1] == len("% !TEX program = lualatex\n") + 1
    assert el.magico(*una, "program\tlualatex") is None
    assert el.magico("% !TeX program = xelatex\na", 0, 0, "program\tlualatex")[0] == "% !TEX program = lualatex\na"


@pytest.mark.parametrize("trozo, formula", [("\\frac{a}{b}", True), ("$x$", False), ("Un párrafo.", False), ("\\begin{pmatrix}1\\end{pmatrix}", True),
                                            ("\\begin{equation}x_1\\end{equation}", False), ("\\ref{a_b}", False)])
def test_una_formula_suelta_se_compila_como_formula(trozo, formula):
    assert vista_previa.como_formula(trozo).startswith("\\[") is formula


def test_la_previa_se_prepara_en_la_cache(tmp_path):
    muestra = copiar_muestra(tmp_path / "m")
    principal = muestra / "tesis-multiarchivo" / "principal.tex"
    antes = sorted(p.name for p in principal.parent.rglob("*"))
    d = vista_previa.preparar(str(principal), "$x$", tmp_path / "cache", ["/no/existe"])
    assert Path(d["tex"]).is_relative_to(tmp_path / "cache") and d["argv"][0] == "lualatex" and "/no/existe" not in d["entorno"]["TEXINPUTS"]
    assert "\\usepackage{amsmath}" in Path(d["tex"]).read_text() and "tableofcontents" not in Path(d["tex"]).read_text()
    assert sorted(p.name for p in principal.parent.rglob("*")) == antes
    assert "error" in vista_previa.preparar(str(principal.parent / "capitulos" / "metodo.tex"), "x", tmp_path / "cache")


def test_error_de_un_registro():
    assert vista_previa.error_de("bla\n! Undefined control sequence.\n<recently read>\nl.12 \\nada\n") == "Undefined control sequence. l.12 \\nada"


VENTANA = r'''
import json, os, sys, time; sys.path.insert(0, sys.argv[1])
from latex_app import aplicacion
from gui_comun.nucleo import Aplicacion
from gui_comun.qt import QObject, QTimer
from PySide6.QtCore import QEventLoop
app = Aplicacion("latex-studio", "LaTeX Studio", version="prueba", nombre_ajustes="LatexStudio")
z = aplicacion.construir(app)
errores = []
app.motor.warnings.connect(lambda avisos: errores.extend(a.toString() for a in avisos))
z["proyectos"].detectar_ya()
assert app.cargar(aplicacion.QML_DIR / "Main.qml")
raiz = app.motor.rootObjects()[0]
a, i, ed, comp, busq, esc = (z[n] for n in ("acciones", "interfaz", "editor", "comprobacion", "busqueda", "escritura"))
principal = sys.argv[2]; capitulo = os.path.join(os.path.dirname(principal), "capitulos", "metodo.tex")
def espera(cond=lambda: False, tope=1.0):
    fin = time.monotonic() + tope
    while not cond() and time.monotonic() < fin:
        b = QEventLoop(); QTimer.singleShot(30, b.quit); b.exec()
from PySide6.QtQml import QQmlExpression, QQmlEngine
def js(codigo):
    x = QQmlExpression(QQmlEngine.contextForObject(raiz), raiz, codigo); v = x.evaluate()
    if x.hasError(): raise RuntimeError(x.error().toString())
    return v[0] if isinstance(v, tuple) else v
def texto(): return js("editor().area.text")
def poner(t, x, y=None):
    js("(() => { const e = editor(); e.area.text = %s; e.area.select(%d, %d); e.recalcular() })()" % (json.dumps(t), x, x if y is None else y))
def disparar(n): a.accion(n).disparar(); espera(tope=0.15)
r = {}
def correr():
    i.pedir.emit("abrir_proyecto", {"ruta": principal}); espera(lambda: ed.abiertos.filas > 0, 20); espera(tope=0.4)
    i.pedir.emit("ir_a", {"archivo": capitulo, "linea": 1}); espera(lambda: ed.actual == capitulo, 5); espera(lambda: comp.ruta == capitulo, 5)
    r["sano"] = comp.modelo.todas(); r["modificados"] = ed.modificados
    t = texto()
    x = t.index("\\ref{fig:esquema}") + 7
    poner(t, x); disparar("latex.definicion"); r["definicion"] = js("editor().lineaActual")
    poner(t, x); disparar("latex.usos"); r["usos"] = busq.total
    i.pedir.emit("operar_en", {"rutas": [capitulo], "op": "etiqueta.renombrar", "arg": "fig:esquema\tfig:otra"}); espera(tope=0.3)
    r["renombrada"] = [texto().count("fig:otra"), texto().count("fig:esquema")]
    r["disco"] = "fig:otra" in open(capitulo).read()
    poner("\\begin{tabular}{ll}\na & b \\\\\n\\end{tabular}", 22); disparar("tabla.columna_derecha"); r["tabla"] = texto()
    poner("\\ref{nada}\n\\begin{x}\n", 0); espera(lambda: comp.total == 2, 4); r["comprobacion"] = [comp.total, comp.errores, comp.lineas]
    i.pedir.emit("buscar_proyecto", {}); espera(tope=0.3); busq.buscar("Método", False, False, False, {}); r["busqueda"] = busq.rutas
    r["compilados"] = [esc.compilar_trozo("\\frac{a}{b}"), esc.compilar_trozo("\\nohay")] if len(sys.argv) > 3 else []
    saltar = {"latex.documentacion", "latex.previa", "latex.pegar_escapado"}
    for n in a.nombres():                                       # todas las nuevas, sobre un texto cualquiera: ninguna rompe
        if n.split(".")[0] in ("latex", "mate", "tabla", "cita", "bib", "comprobar") and n not in saltar:
            poner("\\begin{tabular}{ll}\na & b \\\\\nc & d \\\\\n\\end{tabular}", 22, 23); a.accion(n).disparar()
    espera(tope=0.5)
    r["conflictos"] = a.conflictos()
    app.app.quit()
def con_salida():
    try: correr()
    finally: app.app.quit()
QTimer.singleShot(300, con_salida); app.app.exec(); app.cerrar()
print(json.dumps({"errores": errores, **r}, default=str))
'''


@requiere_sistema
@requiere_lualatex
def test_la_ventana_con_la_muestra(tmp_path):
    muestra = copiar_muestra(tmp_path / "proyectos")
    env = entorno_gui(tmp_path)
    env.update(WRITING_DIR=str(muestra), DESPACHO_DIR=str(tmp_path / "despacho"), LATEX_STUDIO_DOCUMENTOS=str(muestra))
    (tmp_path / "despacho").mkdir()
    previa = ["previa"] if shutil.which("pdftoppm") else []
    p = correr_python(VENTANA, env, str(muestra / "tesis-multiarchivo" / "principal.tex"), *previa)
    assert p.returncode == 0, p.stderr[-3000:]
    r = json.loads(p.stdout.strip().splitlines()[-1])
    assert [e for e in r["errores"] if "Error" in e or "is not" in e or "Unable" in e] == []
    assert r["sano"] == [] and r["modificados"] == []
    assert r["definicion"] == 22 and r["usos"] == 2
    assert r["renombrada"] == [2, 0] and r["disco"] is False
    assert r["tabla"] == "\\begin{tabular}{lll}\na &  & b \\\\\n\\end{tabular}"
    assert r["comprobacion"] == [2, 1, {"1": "aviso", "2": "error"}]
    assert any(x.endswith("metodo.tex") for x in r["busqueda"])
    if previa:
        bien, mal = r["compilados"]
        assert Path(bien["imagen"]).is_file() and "Undefined control sequence" in mal["error"]
    assert r["conflictos"] == {}

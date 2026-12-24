"""test_modernizacion.py — lo que cambió la modernización del 2026-12-24 (programa de `meta`, sesión de LaTeX Studio):

- el capturador ya no reconstruye la base de fuentes de LuaTeX en cada captura (su «cuelgue» en lote) ni espera sin plazo;
- lo roto: las rutas no se cortan por el medio, los contadores en cero no van teñidos de alarma, Ctrl+B es una acción del
  menú (ningún `Shortcut` suelto) y todo control sin texto declara su nombre accesible (R14);
- la organización: el panel inferior en tres grupos con sus nueve vistas, oculto en Proyectos; ocho menús con todas las
  órdenes de antes; las tarjetas dicen su estado con icono y texto, y la cuadrícula se maneja con el teclado.

La ventana se abre sin pantalla con el Python del sistema sobre la muestra copiada a un temporal, como en test_studio.py.
"""

from __future__ import annotations

import importlib.util
import json
import re

from conftest import STUDIO, copiar_muestra, correr_python, entorno_gui, requiere_sistema
from qml_estatico import sin_comentarios, sin_nombre_accesible

QML = STUDIO / "latex_app" / "qml"


# ------------------------------------------------------------------ el capturador
def _capturar():
    spec = importlib.util.spec_from_file_location("capturar_studio", STUDIO / "capturar.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_el_capturador_no_reconstruye_las_fuentes_de_luatex(tmp_path, monkeypatch):
    """Con la carpeta de inicio temporal, `TEXMFVAR` caía dentro de ella y luaotfload rehacía su base de nombres en cada
    captura (38,9 s frente a 1,4 s): la caché de TeX del capturador es persistente y está fuera de la carpeta temporal."""
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    capturar = _capturar()
    carpeta = tmp_path / "captura"
    env = capturar.entorno(carpeta)
    tex = env["TEXMFVAR"]
    assert tex == str(tmp_path / "cache" / "latex-studio" / "captura" / "texmf-var") and (tmp_path / "cache").is_dir()
    assert not tex.startswith(str(carpeta)), "la caché de TeX se borraría con la carpeta de la captura"
    assert capturar.cache_de_tex() == capturar.cache_de_tex()                  # la misma en la siguiente captura
    # aislado del autor y sin pantalla (el entorno común de la familia): inicio, preferencias y caché temporales
    assert env["HOME"].startswith(str(carpeta)) and env["XDG_CONFIG_HOME"].startswith(str(carpeta))
    assert env["XDG_CACHE_HOME"].startswith(str(carpeta)) and env["QT_QPA_PLATFORM"] == "offscreen"
    assert env["WRITING_DIR"].startswith(env["HOME"]) and env["DESPACHO_DIR"].startswith(env["HOME"])
    assert (carpeta / "home" / "autor" / "Documentos" / "escritura" / "tesis-multiarchivo" / "principal.tex").is_file()


def test_el_capturador_espera_con_plazo():
    codigo = (STUDIO / "capturar.py").read_text(encoding="utf-8")
    assert "--limite" in codigo and "time.monotonic() > limite" in codigo and "return 3 if vencido" in codigo


# ------------------------------------------------------------------ lo roto, leído en el QML
def test_las_rutas_no_se_cortan_por_el_medio():
    """La carpeta de la ficha, la ruta bajo el editor y el origen del registro van en `EtiquetaRuta` (cortada por el
    principio, «~» por la carpeta de inicio, entera en la ayuda); en los diálogos, `ElideLeft`."""
    etiqueta = (QML / "componentes" / "EtiquetaRuta.qml").read_text(encoding="utf-8")
    assert "elide: Text.ElideLeft" in etiqueta and "QQC2.ToolTip.text: ruta" in etiqueta and "Accessible.name" in etiqueta
    for nombre in ("PaginaProyectos", "EspacioEscritura", "RegistroCompilacion"):
        codigo = sin_comentarios((QML / "componentes" / f"{nombre}.qml").read_text(encoding="utf-8"))
        assert "EtiquetaRuta" in codigo and "ElideMiddle" not in codigo, nombre
    for nombre, campos in (("DialogoNuevo", ("modelData.carpeta", "dialogo.revision.destino")), ("DialogoFicha", ("dialogo.revision.archivo",))):
        codigo = (QML / "componentes" / f"{nombre}.qml").read_text(encoding="utf-8")
        for campo in campos:
            trozo = codigo[codigo.index(campo):][:260]
            assert "ElideLeft" in trozo and "ElideMiddle" not in trozo, (nombre, campo)


def test_todo_control_sin_texto_declara_su_nombre_accesible():
    """R14. Eran 31 (17 en «Insertar», 5 en la ficha, los campos de búsqueda, dos enlaces de solo ratón…)."""
    faltan = [x for qml in sorted(QML.rglob("*.qml")) for x in sin_nombre_accesible(qml)]
    assert not faltan, "\n".join(faltan)


def test_ningun_atajo_fuera_del_menu():
    """La barra de menú es la única que registra atajos (gui-comun): ningún `Shortcut` suelto en el QML del studio."""
    for qml in QML.rglob("*.qml"):
        assert not re.search(r"(?<![\w.])Shortcut\s*\{", sin_comentarios(qml.read_text(encoding="utf-8"))), qml.name


def test_el_panel_inferior_agrupa_en_tres():
    codigo = (QML / "componentes" / "PanelTrabajo.qml").read_text(encoding="utf-8")
    grupos = re.findall(r"\{ clave: \"(\w+)\", texto: \"[^\"]+\", icono", codigo)
    assert grupos == ["problemas", "buscar", "actividad"]
    hojas = re.search(r"readonly property var orden: \[([^\]]+)\]", codigo).group(1).replace('"', "").split(", ")
    assert hojas == ["compilador", "revision", "comprobacion", "buscar", "latex", "cola", "historial", "salida", "aplicacion"]   # las nueve
    assert "PanelInferior {" not in sin_comentarios((QML / "Main.qml").read_text(encoding="utf-8"))


# ------------------------------------------------------------------ la ventana abierta
# ---------------------------------------------------------------------------------------- el texto de la ventana (ronda 2)
# El autor pidió menos letras: rótulos cortos, sin párrafos de ayuda en la vista ni tono de asistente. Lo vigilan un tope
# de longitud para todo texto del QML y de las descripciones de las acciones, y la ausencia de los giros retirados.
TOPE_QML = 90            # una frase de un diálogo de confirmación; un rótulo o una pista quedan muy por debajo
TOPE_DESCRIPCION = 60    # la pista de una acción (menú, paleta)
GIROS = re.compile(r"Aquí puedes|Puedes |Listo[:.!]|[Rr]ecuerda|[Tt]en en cuenta|no te preocupes|¡|Pulsa |para que lo revises")


def _cadenas(texto: str):
    return re.findall(r'"((?:[^"\\]|\\.)*)"', texto)


def test_el_texto_de_la_ventana_es_corto():
    largas, giros, rayas = [], [], []
    for archivo in sorted(QML.rglob("*.qml")):
        for n, linea in enumerate(sin_comentarios(archivo.read_text(encoding="utf-8")).splitlines(), start=1):
            for cadena in _cadenas(linea):
                if " " not in cadena:
                    continue
                if len(cadena) > TOPE_QML:
                    largas.append(f"{archivo.name}:{n} ({len(cadena)})")
                if GIROS.search(cadena):
                    giros.append(f"{archivo.name}:{n} {cadena[:50]}")
                if " — " in cadena and "LaTeX Studio" not in cadena:     # el título de la ventana sí la lleva (KDE)
                    rayas.append(f"{archivo.name}:{n}")
    assert largas == [] and giros == [] and rayas == []


def test_las_descripciones_de_las_acciones_son_cortas():
    fuente = (STUDIO / "latex_app" / "aplicacion.py").read_text(encoding="utf-8")
    pistas = ["".join(_cadenas(x)) for x in re.findall(r'descripcion=((?:\s*"(?:[^"\\]|\\.)*")+)', fuente)]
    assert len(pistas) > 30
    assert [p for p in pistas if len(p) > TOPE_DESCRIPCION or GIROS.search(p)] == []


def test_el_mensaje_del_compilador_no_se_corta_en_la_franja():
    texto = (QML / "componentes" / "EspacioEscritura.qml").read_text(encoding="utf-8")
    bloque = texto[texto.index('objectName: "mensajeFranja"'):][:500]
    assert "wrapMode: Text.WordWrap" in bloque and "maximumLineCount: 2" in bloque and "QQC2.ToolTip.text: text" in bloque


def test_los_tonos_salen_del_sistema_de_diseno():
    sueltos = [a.name for a in sorted(QML.rglob("*.qml")) if "Qt.alpha(" in sin_comentarios(a.read_text(encoding="utf-8"))]
    assert sueltos == []


VENTANA = r"""
import sys, json, time; sys.path.insert(0, sys.argv[1])
from latex_app import aplicacion
from gui_comun.nucleo import Aplicacion
from gui_comun.qt import QTimer
from PySide6.QtCore import QMetaObject, QObject, Q_ARG, Qt, QCoreApplication, QEvent
from PySide6.QtGui import QKeyEvent
app = Aplicacion("latex-studio", "LaTeX Studio", version="prueba", nombre_ajustes="LatexStudio")
piezas = aplicacion.construir(app)
errores = []
app.motor.warnings.connect(lambda avisos: errores.extend(a.toString() for a in avisos))
piezas["proyectos"].detectar_ya()
app.cargar(aplicacion.QML_DIR / "Main.qml")
raiz = app.motor.rootObjects()[0]
a, p, i, c = piezas["acciones"], piezas["proyectos"], piezas["interfaz"], piezas["compilacion"]
principal = sys.argv[2]
r = {}
def items(item):                      # el árbol visual entero (los ítems de un Loader o un Repeater no salen en findChildren)
    yield item
    for h in item.childItems():
        yield from items(h)
def todos():
    return [x for raices in (raiz.property("contentItem"), raiz.property("header")) if raices is not None for x in items(raices)]
def panel():
    return raiz.property("inferior")
def tecla(k):
    for tipo in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
        QCoreApplication.sendEvent(raiz, QKeyEvent(tipo, k, Qt.KeyboardModifier.NoModifier))
def hojas(nodo):
    for e in nodo:
        if e.get("tipo") == "menu":
            yield from hojas(e["elementos"])
        elif e.get("nombre"):
            yield e["nombre"]
pasos = []
def paso(ms, f, cuando=None):
    pasos.append((ms, f, cuando))
def correr():
    if not pasos:
        app.app.quit(); return
    ms, f, cuando = pasos.pop(0)
    inicio = time.monotonic()
    def uno():
        # por condición y no por tiempo fijo: bajo carga, crear las tarjetas o abrir un proyecto tarda más
        if cuando is not None and not cuando() and time.monotonic() - inicio < 30:
            QTimer.singleShot(50, uno); return
        try:
            f()
        except Exception as e:
            r.setdefault("fallos", []).append(repr(e))
        correr()
    QTimer.singleShot(ms, uno)
def tarjetas():
    return [x for x in todos() if x.property("textoEstado") is not None]

def en_proyectos():
    r["menus"] = [m["titulo"] for m in a.menus]
    r["en_menus"] = sorted(n for m in a.menus for n in hojas(m["elementos"]))
    r["acciones"] = a.nombres()
    r["conflictos"] = a.conflictos()
    r["ctrl_b"] = [a.accion("compilar.compilar_b").atajo, a.accion("compilar.compilar").atajo]
    r["panel_en_proyectos"] = raiz.property("mostrarInferior")
    r["tarjetas"] = [[t.property("textoEstado"), bool(t.property("fila")["icono"]["estado"])] for t in tarjetas()]
    rejilla = next(x for x in todos() if x.objectName() == "rejillaProyectos")
    raiz.requestActivate()
    QMetaObject.invokeMethod(rejilla, "forceActiveFocus")
    r["rejilla"] = rejilla
def teclado():
    rejilla = r.pop("rejilla")
    r["foco"] = bool(rejilla.property("activeFocus"))
    pagina = next(x for x in todos() if x.property("marcadas") is not None and x.property("enLista") is not None)
    rejilla.setProperty("currentIndex", 0)
    antes = pagina.property("actual")
    tecla(Qt.Key.Key_Right)
    r["flecha"] = [antes != pagina.property("actual"), rejilla.property("currentIndex")]
    tecla(Qt.Key.Key_Space)
    r["marcadas"] = len(pagina.property("marcadas").toVariant() if hasattr(pagina.property("marcadas"), "toVariant") else pagina.property("marcadas"))
    r["pagina"] = pagina
def abrir():
    r.pop("pagina")
    i.pedir.emit("abrir_proyecto", {"ruta": principal})
def en_escritura():
    r["vista"] = i.vista
    r["panel_al_abrir"] = raiz.property("mostrarInferior")
    c.terminada.emit(p.principal, False)                       # una compilación que falla
    r["panel_tras_fallar"] = [raiz.property("mostrarInferior"), panel().property("grupo"), panel().property("hoja")]
    i.pedir.emit("revisar_estilo", {})
    r["revision"] = [raiz.property("mostrarInferior"), panel().property("grupo"), panel().property("hoja")]
    QMetaObject.invokeMethod(panel(), "mostrar", Q_ARG("QVariant", "cola"))
    r["cola"] = [panel().property("grupo"), panel().property("hoja")]
    QMetaObject.invokeMethod(panel(), "mostrar", Q_ARG("QVariant", "problemas"))      # un grupo vuelve a su última hoja
    r["vuelve"] = [panel().property("grupo"), panel().property("hoja")]
    QMetaObject.invokeMethod(panel(), "mostrarExtra", Q_ARG("QVariant", 6))           # el índice antiguo de «Buscar»
    r["extra"] = [panel().property("grupo"), panel().property("hoja")]
    QMetaObject.invokeMethod(panel(), "mostrar", Q_ARG("QVariant", "compilador"))
def contadores():
    pildoras = {x.property("text").split("  ")[0]: x for x in todos() if x.property("elegida") is not None and "  " in str(x.property("text") or "")
                and str(x.property("text")).split("  ")[0] in ("Errores", "Avisos", "Tipografía")}
    r["contadores"] = {k: [v.property("text"), v.property("color").name()] for k, v in pildoras.items()}
    selectores = {x.objectName(): [o["texto"] for o in x.property("visibles").toVariant()] for x in todos() if x.objectName() in ("gruposInferior", "hojasInferior")}
    r["selectores"] = selectores
    i.fijarVista("proyectos")
def de_vuelta():
    r["panel_de_vuelta"] = raiz.property("mostrarInferior")
    i.fijarVista("escritura")
def otra_vez():
    r["panel_otra_vez"] = raiz.property("mostrarInferior")
def compila_lo_escrito():                 # F5 con cambios sin guardar: guarda antes y compila lo que se ve (§1.33)
    from PySide6.QtQml import QQmlEngine, QQmlExpression
    from pathlib import Path
    QQmlExpression(QQmlEngine.contextForObject(raiz), raiz, "espacio.editorActual.area.insert(0, '% cambio de prueba\\n')").evaluate()
    editor = piezas["editor"]
    abierto = editor.actual
    lanzadas = []
    c.lanzar = lambda ruta, que: lanzadas.append(que) or True        # sin correr LuaLaTeX: aquí se prueba el guardado
    antes = [editor.hayModificados, Path(abierto).read_text(encoding="utf-8").startswith("% cambio de prueba")]
    ok = c.compilar()
    r["compila_lo_escrito"] = [antes, ok, list(lanzadas), editor.hayModificados,
                               Path(abierto).read_text(encoding="utf-8").startswith("% cambio de prueba")]
    piezas["ajustes"].guardarAlCompilar = False                      # apagado: compila lo del disco, como antes
    QQmlExpression(QQmlEngine.contextForObject(raiz), raiz, "espacio.editorActual.area.insert(0, '% otro\\n')").evaluate()
    c.compilar()
    r["sin_guardar_al_compilar"] = [editor.hayModificados, Path(abierto).read_text(encoding="utf-8").startswith("% otro"), lanzadas]

paso(300, en_proyectos, lambda: len(tarjetas()) == p.total)
paso(100, teclado, lambda: bool(r["rejilla"].property("activeFocus")))
paso(100, abrir)
paso(300, en_escritura, lambda: i.vista == "escritura" and piezas["editor"].abiertos.filas > 0)
paso(400, contadores); paso(200, de_vuelta); paso(200, otra_vez)
paso(200, compila_lo_escrito)
correr()
app.app.exec(); app.cerrar()
r["errores"] = errores
print(json.dumps(r))
"""

# las órdenes que estaban en los once menús de antes: ninguna se pierde al plegarlos en ocho
DE_ANTES = ("mate.simbolos", "mate.matriz", "tabla.nueva", "latex.definicion", "latex.usos", "latex.previa", "compilar.compilar",
            "compilar.seleccion", "escritura.matriz", "escritura.entrega", "texstudio.configurar", "app.ajustes", "ayuda.atajos")


@requiere_sistema
def test_la_ventana_modernizada(tmp_path):
    muestra = copiar_muestra(tmp_path / "documentos" / "muestra")
    env = entorno_gui(tmp_path, WRITING_DIR=str(muestra), DESPACHO_DIR=str(tmp_path / "sin-despacho"),
                      LATEX_STUDIO_DOCUMENTOS=str(tmp_path / "documentos"))
    r = correr_python(VENTANA, env, str(muestra / "tesis-multiarchivo" / "principal.tex"))
    assert r.returncode == 0, f"código {r.returncode}\n{r.stderr[-3000:]}"
    d = json.loads(r.stdout.strip().splitlines()[-1])
    assert not d.get("fallos"), d.get("fallos")
    graves = [e for e in d["errores"] if "TypeError" in e or "ReferenceError" in e or "is not a type" in e or "Unable to assign" in e]
    assert not graves, "\n".join(graves)

    # menos menús, las mismas órdenes: de once a ocho, y toda acción visible sigue en la barra (R9)
    assert d["menus"] == ["&Archivo", "&Editar", "&LaTeX", "&Ver", "&Compilar", "&Herramientas", "A&justes", "Ay&uda"]
    for nombre in DE_ANTES:
        assert nombre in d["en_menus"], nombre
    assert len(d["en_menus"]) == len(set(d["en_menus"])), "una orden está dos veces en los menús"
    # Ctrl+B es una acción del menú, sin chocar con ninguna
    assert d["ctrl_b"] == ["Ctrl+B", "F5"] and "compilar.compilar_b" in d["en_menus"] and d["conflictos"] == {}

    # las tarjetas dicen su estado con icono y con texto (no solo con un color)
    assert len(d["tarjetas"]) == 6 and all(texto and icono for texto, icono in d["tarjetas"]), d["tarjetas"]
    # la cuadrícula, con el teclado: la flecha cambia el elegido y Espacio lo marca (con el ratón, Ctrl+clic)
    assert d["foco"], "la cuadrícula no toma el foco"
    assert d["flecha"] == [True, 1] and d["marcadas"] == 1, (d["flecha"], d["marcadas"])

    # el panel inferior: oculto en Proyectos; compilar con fallo no lo abre (nada se mueve mientras se escribe), pero deja
    # elegida la hoja de sus problemas; pedir una vista sí lo abre, en su grupo
    assert d["panel_en_proyectos"] is False and d["vista"] == "escritura" and d["panel_al_abrir"] is False
    assert d["panel_tras_fallar"] == [False, "problemas", "compilador"]
    assert d["revision"] == [True, "problemas", "revision"]
    assert d["cola"] == ["actividad", "cola"] and d["vuelve"] == ["problemas", "revision"] and d["extra"] == ["buscar", "buscar"]
    assert d["selectores"]["gruposInferior"] == ["Problemas", "Buscar", "Actividad"]
    assert d["selectores"]["hojasInferior"] == ["Compilador", "Revisión", "Comprobación"]
    # cada vista recuerda su panel: abierto en Escritura, se oculta al volver a Proyectos y reaparece al regresar
    assert d["panel_de_vuelta"] is False and d["panel_otra_vez"] is True
    # compilar guarda antes lo que hay en el editor y compila eso; apagado en Ajustes, compila lo del disco
    assert d["compila_lo_escrito"] == [[True, False], True, ["compilar"], False, True]
    assert d["sin_guardar_al_compilar"] == [True, False, ["compilar", "compilar"]]

    # los contadores en cero, en neutro: «Errores 0» y «Avisos 0» con el mismo color tenue que «Tipografía 0»
    c = d["contadores"]
    assert set(c) == {"Errores", "Avisos", "Tipografía"}, c
    assert c["Errores"][0].endswith("0") and c["Errores"][1] == c["Tipografía"][1] == c["Avisos"][1], c

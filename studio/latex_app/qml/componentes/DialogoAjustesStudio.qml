// DialogoAjustesStudio — «Configurar LaTeX Studio…» (Ctrl+Mayús+,): Carpetas de trabajo (las de omisión, que salen de
// core/env.py, y las añadidas con el diálogo de carpetas de KDE; la profundidad), Compilación (rutas de TeX extra,
// compilar al guardar), Editor (tamaño de letra, ajuste de líneas), Escritura (cierres, sangría, comprobación) y Sistema (editor externo y terminal). Todo va a los
// ajustes del usuario (QSettings), nunca al repo.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import org.kde.kirigamiaddons.formcard as FormCard
import GuiComun

DialogoAjustes {
    id: dialogo
    title: "Configurar LaTeX Studio"
    readonly property var a: studio.ajustes
    modulos: [
        { titulo: "Carpetas de trabajo", icono: "folder-open", pagina: paginaCarpetas },
        { titulo: "Compilación", icono: "run-build", pagina: paginaCompilacion },
        { titulo: "Editor", icono: "document-edit", pagina: paginaEditor },
        { titulo: "Escritura", icono: "code-context", pagina: paginaEscribir },
        { titulo: "Sistema", icono: "configure", pagina: paginaSistema }
    ]
    onGuardado: { dialogo.a.guardar(); ventana.mensajes.mostrar("Preferencias guardadas.", "positivo") }

    ElegirCarpeta {
        id: selectorRutaTex
        titulo: "Ruta de TeX (clases y paquetes de un marco)"
        onElegida: ruta => { const e = dialogo.a.anadirRutaTex(ruta); if (e) ventana.mensajes.mostrar(e, "error") }
    }

    Component {
        id: paginaCarpetas
        ColumnLayout {
            FormCard.FormHeader { title: "Dónde se buscan proyectos" }
            FormCard.FormCard {
                Repeater {
                    model: dialogo.a.carpetas
                    delegate: FormCard.FormSwitchDelegate {
                        required property var modelData
                        text: modelData.nombre + (modelData.existe ? "" : " (no existe)")
                        description: modelData.ruta + " · " + modelData.origen
                        checked: modelData.activa
                        enabled: modelData.existe || modelData.quitable
                        onToggled: modelData.quitable ? (checked ? null : dialogo.a.quitarCarpeta(modelData.ruta)) : dialogo.a.activarCarpeta(modelData.ruta, checked)
                    }
                }
                FormCard.FormButtonDelegate { text: "Añadir una carpeta…"; icon.name: "list-add"; onClicked: studio.interfaz.pedir("anadir_carpeta", {}) }
            }
            FormCard.FormHeader { title: "Recorrido" }
            FormCard.FormCard {
                FormCard.FormSpinBoxDelegate { label: "Profundidad (carpetas por debajo de cada una)"; from: 1; to: 12; value: dialogo.a.profundidad; onValueChanged: dialogo.a.profundidad = value }
                FormCard.FormTextDelegate { text: "Se saltan las carpetas ocultas, node_modules, _site, _freeze, .quarto, site_libs, .build y build. Lo leído se guarda en una caché: la segunda búsqueda solo relee lo que cambió." }
            }
        }
    }
    Component {
        id: paginaCompilacion
        ColumnLayout {
            FormCard.FormHeader { title: "Motor" }
            FormCard.FormCard {
                FormCard.FormTextDelegate { text: "Cada proyecto se compila con su compilador y su motor: el de su marco (scripts/build.sh), latexmk si tiene latexmkrc, o script_compilar_latex con el motor que declare (% !TEX program, arara) y, sin declaración, LuaLaTeX + Biber." }
                FormCard.FormSwitchDelegate { text: "Compilar al guardar"; description: "Ctrl+S guarda y compila el proyecto abierto"; checked: dialogo.a.compilarAlGuardar; onToggled: dialogo.a.compilarAlGuardar = checked }
                FormCard.FormSwitchDelegate { text: "Abrir el panel de problemas si la compilación falla"; description: "Apagado (por omisión): el primer problema se dice bajo el editor y el panel se abre con F4, sin mover lo que escribes"; checked: dialogo.a.abrirPanelAlFallar; onToggled: dialogo.a.abrirPanelAlFallar = checked }
                FormCard.FormSwitchDelegate { text: "Doble clic en el PDF: ir al código en TeXstudio"; description: "SyncTeX hacia TeXstudio en vez de este editor (para quien escribe en TeXstudio y ve el PDF aquí)"; checked: dialogo.a.saltarATexstudio; onToggled: dialogo.a.saltarATexstudio = checked }
                FormCard.FormSwitchDelegate { text: "Ver el PDF en Okular, en una ventana aparte"; description: "Apagado (por omisión): el PDF se ve a la derecha del código, se recarga al compilar y hace SyncTeX en los dos sentidos. Encendido: Okular en su ventana, que también recarga solo; Ctrl+clic en el editor lleva al punto del PDF en Okular"; checked: dialogo.a.visorOkular; onToggled: dialogo.a.visorOkular = checked }
                FormCard.FormButtonDelegate { text: "Volver del PDF al código desde Okular…"; icon.name: "okular"; description: "Que Mayús+clic en Okular abra el código en esta ventana"; onClicked: studio.interfaz.pedir("configurar_okular", {}) }
                FormCard.FormButtonDelegate { text: "Compilar desde TeXstudio con LaTeX Studio…"; icon.name: "texstudio"; description: "Que «Compilar» de TeXstudio use la receta de esta ventana"; onClicked: studio.interfaz.pedir("configurar_texstudio", {}) }
                FormCard.FormSwitchDelegate { text: "Compilar cuando otro programa guarde"; description: "Al trabajar con TeXstudio u otro editor: cuando un archivo del proyecto abierto cambia fuera de la ventana, se compila aquí (lo cambiado se recarga siempre)"; checked: dialogo.a.compilarAlCambiarFuera; onToggled: dialogo.a.compilarAlCambiarFuera = checked }
            }
            FormCard.FormHeader { title: "Rutas de TeX extra (TEXINPUTS)" }
            FormCard.FormCard {
                Repeater {
                    model: dialogo.a.rutasTex
                    delegate: FormCard.FormButtonDelegate {
                        required property var modelData
                        text: modelData
                        icon.name: "list-remove"
                        description: "Quitar de la lista (la carpeta no se toca)"
                        onClicked: dialogo.a.quitarRutaTex(modelData)
                    }
                }
                FormCard.FormButtonDelegate { text: "Añadir una ruta…"; icon.name: "list-add"; onClicked: selectorRutaTex.abrir("") }
                FormCard.FormTextDelegate { text: "Para compilar con script_compilar_latex o latexmk documentos cuyas clases viven en un marco que no está instalado en TeX Live." }
            }
        }
    }
    Component {
        id: paginaEditor
        ColumnLayout {
            FormCard.FormHeader { title: "Texto" }
            FormCard.FormCard {
                FormCard.FormSpinBoxDelegate { label: "Tamaño de letra (0: el de la fuente fija del sistema)"; from: 0; to: 32; value: dialogo.a.tamanoLetra; onValueChanged: dialogo.a.tamanoLetra = value }
                FormCard.FormSwitchDelegate { text: "Ajustar las líneas largas"; checked: dialogo.a.ajustarLineas; onToggled: dialogo.a.ajustarLineas = checked }
                FormCard.FormSwitchDelegate { text: "Resaltar la línea y la pareja del cursor"; description: "La línea donde escribes y el paréntesis o la llave que casa con la del cursor"; checked: dialogo.a.resaltarCursor; onToggled: dialogo.a.resaltarCursor = checked }
                FormCard.FormSwitchDelegate { text: "Revisión ortográfica"; description: "Subraya las palabras que no reconoce el corrector de KDE, en su idioma predeterminado (Preferencias del sistema › Revisión ortográfica: elige español); apagada, el código LaTeX no se marca"; checked: dialogo.a.revisarOrtografia; onToggled: dialogo.a.revisarOrtografia = checked }
            }
        }
    }
    Component {
        id: paginaEscribir
        ColumnLayout {
            FormCard.FormHeader { title: "Al escribir" }
            FormCard.FormCard {
                FormCard.FormSwitchDelegate { text: "Cerrar solos los paréntesis, las llaves y los «$»"; description: "Con algo elegido, lo encierran"; checked: dialogo.a.autocierre; onToggled: dialogo.a.autocierre = checked }
                FormCard.FormSwitchDelegate { text: "Sangría y entornos automáticos"; description: "Intro conserva la sangría y, tras un \\begin{…}, escribe su \\end; Tab sangra lo elegido y expande los fragmentos"; checked: dialogo.a.autosangria; onToggled: dialogo.a.autosangria = checked }
                FormCard.FormSwitchDelegate { text: "Comprobar la sintaxis"; description: "Entornos y llaves sin cerrar, referencias y citas que no existen, tablas con celdas de más: un punto en el margen y la pestaña «Comprobación»"; checked: dialogo.a.comprobarAlEscribir; onToggled: dialogo.a.comprobarAlEscribir = checked }
            }
        }
    }
    Component {
        id: paginaSistema
        ColumnLayout {
            function guardar() { dialogo.a.editor = editor.text; dialogo.a.terminal = terminal.text }
            FormCard.FormHeader { title: "Sistema" }
            FormCard.FormCard {
                FormCard.FormTextFieldDelegate { id: editor; label: "Editor externo («Abrir en el editor externo»)"; text: dialogo.a.editor; placeholderText: "kate" }
                FormCard.FormTextFieldDelegate { id: terminal; label: "Terminal («Abrir terminal aquí»)"; text: dialogo.a.terminal; placeholderText: "konsole" }
            }
        }
    }
}

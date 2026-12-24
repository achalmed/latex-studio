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
            FormCard.FormHeader { title: "Carpetas de trabajo" }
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
                FormCard.FormSpinBoxDelegate { label: "Profundidad"; from: 1; to: 12; value: dialogo.a.profundidad; onValueChanged: dialogo.a.profundidad = value }
            }
        }
    }
    Component {
        id: paginaCompilacion
        ColumnLayout {
            FormCard.FormHeader { title: "Compilación" }
            FormCard.FormCard {
                FormCard.FormSwitchDelegate { text: "Guardar al compilar"; checked: dialogo.a.guardarAlCompilar; onToggled: dialogo.a.guardarAlCompilar = checked }
                FormCard.FormSwitchDelegate { text: "Compilar al guardar"; checked: dialogo.a.compilarAlGuardar; onToggled: dialogo.a.compilarAlGuardar = checked }
                FormCard.FormSwitchDelegate { text: "Abrir el panel de problemas al fallar"; checked: dialogo.a.abrirPanelAlFallar; onToggled: dialogo.a.abrirPanelAlFallar = checked }
                FormCard.FormSwitchDelegate { text: "Doble clic en el PDF va a TeXstudio"; checked: dialogo.a.saltarATexstudio; onToggled: dialogo.a.saltarATexstudio = checked }
                FormCard.FormSwitchDelegate { text: "Ver el PDF en Okular"; checked: dialogo.a.visorOkular; onToggled: dialogo.a.visorOkular = checked }
                FormCard.FormButtonDelegate { text: "Configurar Okular…"; icon.name: "okular"; onClicked: studio.interfaz.pedir("configurar_okular", {}) }
                FormCard.FormButtonDelegate { text: "Configurar TeXstudio…"; icon.name: "texstudio"; onClicked: studio.interfaz.pedir("configurar_texstudio", {}) }
                FormCard.FormSwitchDelegate { text: "Compilar cuando otro programa guarde"; checked: dialogo.a.compilarAlCambiarFuera; onToggled: dialogo.a.compilarAlCambiarFuera = checked }
            }
            FormCard.FormHeader { title: "TEXINPUTS" }
            FormCard.FormCard {
                Repeater {
                    model: dialogo.a.rutasTex
                    delegate: FormCard.FormButtonDelegate {
                        required property var modelData
                        text: modelData
                        icon.name: "list-remove"
                        description: "Quitar de la lista"
                        onClicked: dialogo.a.quitarRutaTex(modelData)
                    }
                }
                FormCard.FormButtonDelegate { text: "Añadir una ruta…"; icon.name: "list-add"; onClicked: selectorRutaTex.abrir("") }
            }
        }
    }
    Component {
        id: paginaEditor
        ColumnLayout {
            FormCard.FormHeader { title: "Texto" }
            FormCard.FormCard {
                FormCard.FormSpinBoxDelegate { label: "Tamaño de letra (0: el del sistema)"; from: 0; to: 32; value: dialogo.a.tamanoLetra; onValueChanged: dialogo.a.tamanoLetra = value }
                FormCard.FormSwitchDelegate { text: "Ajustar las líneas largas"; checked: dialogo.a.ajustarLineas; onToggled: dialogo.a.ajustarLineas = checked }
                FormCard.FormSwitchDelegate { text: "Resaltar la línea y la pareja del cursor"; checked: dialogo.a.resaltarCursor; onToggled: dialogo.a.resaltarCursor = checked }
                FormCard.FormSwitchDelegate { text: "Revisión ortográfica"; description: "Con el corrector y el idioma de KDE"; checked: dialogo.a.revisarOrtografia; onToggled: dialogo.a.revisarOrtografia = checked }
            }
        }
    }
    Component {
        id: paginaEscribir
        ColumnLayout {
            FormCard.FormHeader { title: "Al escribir" }
            FormCard.FormCard {
                FormCard.FormSwitchDelegate { text: "Cerrar paréntesis, llaves y «$»"; checked: dialogo.a.autocierre; onToggled: dialogo.a.autocierre = checked }
                FormCard.FormSwitchDelegate { text: "Sangría y \\end automáticos"; checked: dialogo.a.autosangria; onToggled: dialogo.a.autosangria = checked }
                FormCard.FormSwitchDelegate { text: "Comprobar la sintaxis"; checked: dialogo.a.comprobarAlEscribir; onToggled: dialogo.a.comprobarAlEscribir = checked }
            }
        }
    }
    Component {
        id: paginaSistema
        ColumnLayout {
            function guardar() { dialogo.a.editor = editor.text; dialogo.a.terminal = terminal.text }
            FormCard.FormHeader { title: "Sistema" }
            FormCard.FormCard {
                FormCard.FormTextFieldDelegate { id: editor; label: "Editor externo"; text: dialogo.a.editor; placeholderText: "kate" }
                FormCard.FormTextFieldDelegate { id: terminal; label: "Terminal"; text: dialogo.a.terminal; placeholderText: "konsole" }
            }
        }
    }
}

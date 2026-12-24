// DialogoTexstudio — muestra qué cambiaría en la configuración de otro programa para trabajar con LaTeX Studio y lo
// aplica o lo deshace solo al confirmar, con ese programa cerrado (al salir reescribe su configuración). Por omisión,
// TeXstudio («Compilar desde TeXstudio con LaTeX Studio…»: su «Compilar» corre studio/compilar.py, la receta de esta
// ventana); Main.qml lo usa también para Okular (Mayús+clic en el PDF vuelve al código aquí). Los datos y la escritura son
// de studio.sistema (latex_app/texstudio.py, latex_app/okular.py).
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.Dialog {
    showCloseButton: false            // ya hay botones al pie: sin la × roja del encabezado
    id: dialogo
    property string programa: "TeXstudio"
    property var estadoDe: () => studio.sistema.estadoTexstudio()
    property var aplicarDe: () => studio.sistema.configurarTexstudio()
    property var deshacerDe: () => studio.sistema.deshacerTexstudio()
    property string explicacion: "«Compilar» de TeXstudio usará la receta de esta ventana. Cambia estas claves de "
    property string hecho: "TeXstudio configurado."
    property string yaEsta: "TeXstudio ya está configurado."
    property var estado: ({ instalado: false, abierto: false, existe: false, configurado: false, ini: "", enlace: "", orden: "", cambios: [] })
    title: "Configurar TeXstudio"
    preferredWidth: Kirigami.Units.gridUnit * 44
    standardButtons: Kirigami.Dialog.Close
    padding: Kirigami.Units.largeSpacing

    function abrir() {
        dialogo.estado = dialogo.estadoDe()
        dialogo.open()
    }
    function hecha(error, aviso) {
        if (error) { ventana.mensajes.mostrar(error, "error"); dialogo.estado = dialogo.estadoDe(); return }
        ventana.mensajes.mostrar(aviso, "positivo")
        dialogo.close()
    }

    customFooterActions: [
        Kirigami.Action {
            text: "Actualizar"; icon.name: "view-refresh"
                        onTriggered: dialogo.estado = dialogo.estadoDe()
        },
        Kirigami.Action {
            text: "Deshacer"; icon.name: "edit-undo"
            enabled: dialogo.estado.instalado && !dialogo.estado.abierto
            tooltip: "Restaura el respaldo"
            onTriggered: dialogo.hecha(dialogo.deshacerDe(), dialogo.programa + ": configuración restaurada.")
        },
        Kirigami.Action {
            text: "Aplicar"; icon.name: "dialog-ok-apply"
            enabled: dialogo.estado.instalado && dialogo.estado.existe && !dialogo.estado.abierto && dialogo.estado.cambios.length > 0
            onTriggered: dialogo.hecha(dialogo.aplicarDe(), dialogo.hecho)
        }
    ]

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            visible: !dialogo.estado.instalado
            type: Kirigami.MessageType.Error
            text: dialogo.programa + " no está instalado."
        }
        Kirigami.InlineMessage {
            Layout.fillWidth: true
            visible: dialogo.estado.instalado && dialogo.estado.abierto
            type: Kirigami.MessageType.Warning
            text: dialogo.programa + " está abierto: ciérralo y pulsa «Actualizar»."
        }
        Kirigami.InlineMessage {
            Layout.fillWidth: true
            visible: dialogo.estado.instalado && !dialogo.estado.existe
            type: Kirigami.MessageType.Warning
            text: dialogo.programa + " no tiene configuración: ábrelo y ciérralo una vez."
        }
        Kirigami.InlineMessage {
            Layout.fillWidth: true
            visible: dialogo.estado.enlace !== ""
            type: Kirigami.MessageType.Information
            text: "La configuración de " + dialogo.programa + " es un enlace a " + dialogo.estado.enlace + "."
        }
        Kirigami.InlineMessage {
            Layout.fillWidth: true
            visible: dialogo.estado.configurado
            type: Kirigami.MessageType.Positive
            text: dialogo.yaEsta
        }
        QQC2.Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            text: dialogo.explicacion + dialogo.estado.ini + ", con respaldo:"
        }
        Repeater {
            model: dialogo.estado.cambios
            delegate: ColumnLayout {
                required property var modelData
                Layout.fillWidth: true
                spacing: 0
                QQC2.Label { text: modelData.clave; font.bold: true }
                QQC2.Label {
                    Layout.fillWidth: true
                    wrapMode: Text.WrapAnywhere
                    font.family: Kirigami.Theme.fixedWidthFont.family
                    font.pointSize: Kirigami.Theme.smallFont.pointSize
                    text: "− " + (modelData.actual || "(sin valor)") + "\n+ " + modelData.nuevo
                }
            }
        }
    }
}

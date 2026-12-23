// DialogoPrevia — «Vista previa de lo elegido» (Ctrl+Alt+V; decisiones §1.30): la fórmula, la tabla o el párrafo, compilado
// solo, con el preámbulo del documento, como imagen. Se compila en la caché: el proyecto no se toca.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.Dialog {
    id: dialogo
    showCloseButton: false            // ya hay un botón al pie
    readonly property var r: studio.escritura.previa
    title: "Vista previa de lo elegido"
    standardButtons: Kirigami.Dialog.Close
    preferredWidth: Kirigami.Units.gridUnit * 40
    preferredHeight: Kirigami.Units.gridUnit * 20
    padding: Kirigami.Units.largeSpacing

    Item {
        implicitHeight: Kirigami.Units.gridUnit * 16
        QQC2.BusyIndicator { anchors.centerIn: parent; running: dialogo.r.estado === "compilando"; visible: running }
        Rectangle {
            anchors.fill: parent
            visible: dialogo.r.estado === "lista"
            color: "white"                             // el papel del PDF, no un color de la ventana
            radius: Kirigami.Units.cornerRadius
            Image {
                id: imagen
                anchors.fill: parent
                anchors.margins: Kirigami.Units.largeSpacing
                fillMode: Image.PreserveAspectFit
                mipmap: true
                source: dialogo.r.imagen ? "file://" + encodeURI(dialogo.r.imagen) : ""
                Accessible.name: "Vista previa"
            }
        }
        Kirigami.PlaceholderMessage {
            anchors.centerIn: parent
            width: parent.width - Kirigami.Units.gridUnit * 4
            visible: dialogo.r.estado === "error"
            icon.name: "dialog-error-symbolic"
            text: "No compila"
            explanation: dialogo.r.error || ""
        }
    }
}

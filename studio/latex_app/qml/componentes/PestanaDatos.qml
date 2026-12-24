// PestanaDatos — los datos que declara el marco: figuras, tablas y cifras de sus paquetes
// (pestaña de BarraLateral; sale de ese archivo en la ronda 2 de la modernización, sin cambiar lo que hace)
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun
import GuiComun.Diseno

// datos del proyecto: lo que declara su marco (latex-studio.yml, sección datos; §8 del contrato)
ColumnLayout {
    id: pestanaDatos
    signal insertarDatos(string texto)
    signal insertarFigura(var figura)
    signal actualizarDatos()
    readonly property var d: studio.datos
    property string filtro: ""
    readonly property var lista: d.elementos.filter(e => !filtro || (e.id + " " + e.titulo).toLowerCase().includes(filtro.toLowerCase()))
    spacing: 0
    ColumnLayout {
        Layout.fillWidth: true
        Layout.margins: Kirigami.Units.smallSpacing
        visible: pestanaDatos.d.disponible
        spacing: Kirigami.Units.smallSpacing
        Repeater {
            model: pestanaDatos.d.paquetes
            QQC2.Label {
                required property var modelData
                Layout.fillWidth: true
                text: modelData.estudio + "@" + modelData.usada + (modelData.nueva ? "  ·  hay " + modelData.ultima : "  ·  al día")
                color: modelData.nueva ? Kirigami.Theme.neutralTextColor : Kirigami.Theme.disabledTextColor
                font: Kirigami.Theme.smallFont
                elide: Text.ElideMiddle
            }
        }
        RowLayout {
            Layout.fillWidth: true
            QQC2.Button {
                text: pestanaDatos.d.hayNueva ? "Traer la versión nueva" : "Actualizar"
                icon.name: "view-refresh"
                highlighted: pestanaDatos.d.hayNueva
                enabled: !pestanaDatos.d.cargando && !studio.tareas.activa
                onClicked: pestanaDatos.actualizarDatos()
                QQC2.ToolTip.text: "Actualiza paquetes, figuras, tablas y cifras"
                QQC2.ToolTip.visible: hovered
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
            }
            QQC2.Button {
                visible: pestanaDatos.d.productor !== ""
                text: pestanaDatos.d.productor
                icon.name: "office-chart-bar"
                onClicked: pestanaDatos.d.abrirProductor()
                QQC2.ToolTip.text: "Rehacer figuras y tablas"
                QQC2.ToolTip.visible: hovered
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
            }
        }
    }
    Kirigami.SearchField {
        Layout.fillWidth: true
        Layout.margins: Kirigami.Units.smallSpacing
        visible: pestanaDatos.d.disponible
        placeholderText: "Filtrar " + pestanaDatos.d.elementos.length + " figuras, tablas y cifras"
        Accessible.name: "Filtrar las figuras, tablas y cifras"
        onTextChanged: pestanaDatos.filtro = text
    }
    ListView {
        id: listaDatos
        Layout.fillWidth: true
        Layout.fillHeight: true
        clip: true
        model: pestanaDatos.lista
        Accessible.name: "Figuras, tablas y cifras del proyecto"
        QQC2.ScrollBar.vertical: QQC2.ScrollBar {}
        delegate: QQC2.ItemDelegate {
            id: filaDato
            required property var modelData
            required property int index
            readonly property bool primera: index === 0 || pestanaDatos.lista[index - 1].tipo !== modelData.tipo
            width: listaDatos.width
            onDoubleClicked: modelData.insertarAlt ? pestanaDatos.insertarFigura(modelData) : pestanaDatos.insertarDatos(modelData.insertar)
            contentItem: ColumnLayout {
                spacing: 0
                QQC2.Label {
                    visible: filaDato.primera
                    Layout.topMargin: filaDato.index === 0 ? 0 : Kirigami.Units.smallSpacing
                    text: filaDato.modelData.tipo
                    font.weight: Font.DemiBold
                    color: Kirigami.Theme.disabledTextColor
                }
                Rectangle {
                    visible: filaDato.modelData.tipo === "Figuras" && miniDato.status === Image.Ready
                    Layout.fillWidth: true
                    Layout.preferredHeight: width * 0.55
                    radius: Kirigami.Units.cornerRadius
                    color: Diseno.capa(Diseno.alfaPozo)
                    border.width: 1
                    border.color: Diseno.borde
                    clip: true
                    Image {
                        id: miniDato
                        anchors.fill: parent
                        anchors.margins: 2
                        fillMode: Image.PreserveAspectFit
                        asynchronous: true
                        cache: false
                        source: { studio.miniaturas.version; return filaDato.modelData.existe && filaDato.modelData.archivo ? studio.miniaturas.url(filaDato.modelData.archivo) : "" }
                    }
                }
                QQC2.Label {
                    Layout.fillWidth: true
                    text: filaDato.modelData.tipo === "Cifras" ? filaDato.modelData.id + "  =  " + filaDato.modelData.titulo
                                                               : (filaDato.modelData.titulo || filaDato.modelData.id)
                    font.family: filaDato.modelData.tipo === "Cifras" ? Kirigami.Theme.fixedWidthFont.family : Kirigami.Theme.defaultFont.family
                    elide: Text.ElideRight
                    color: Kirigami.Theme.textColor
                }
                QQC2.Label {
                    visible: filaDato.modelData.tipo !== "Cifras"
                    Layout.fillWidth: true
                    text: filaDato.modelData.id + (filaDato.modelData.existe ? "" : "  ·  sin importar: Actualizar")
                    font: Kirigami.Theme.smallFont
                    color: Kirigami.Theme.disabledTextColor
                    elide: Text.ElideRight
                }
            }
            QQC2.ToolTip.text: "Doble clic: " + filaDato.modelData.insertar + " en el cursor"
            QQC2.ToolTip.visible: hovered
            QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
        }
        Kirigami.PlaceholderMessage {
            anchors.centerIn: parent
            width: parent.width - Kirigami.Units.gridUnit * 2
            visible: listaDatos.count === 0
            text: !studio.proyectos.hayAbierto ? "Ningún proyecto"
                  : !pestanaDatos.d.disponible ? "Sin datos declarados"
                  : pestanaDatos.d.cargando ? "Leyendo los paquetes…"
                  : pestanaDatos.d.error ? "No se pudieron leer los datos" : "El proyecto no cita paquetes"
            explanation: !pestanaDatos.d.disponible && studio.proyectos.hayAbierto
                         ? ""
                         : pestanaDatos.d.error
        }
    }
}

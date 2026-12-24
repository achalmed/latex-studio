// EtiquetaRuta — una ruta en una línea: la carpeta de inicio como «~» y, si no cabe, cortada por el PRINCIPIO (lo que
// distingue una ruta de otra es su final: la carpeta del proyecto y el archivo), nunca por el medio («/tmp/…/hom…tiarchivo»
// no se leía). Entera en la ayuda emergente y en el nombre accesible.
import QtQuick
import QtQuick.Controls as QQC2
import QtCore
import org.kde.kirigami as Kirigami

QQC2.Label {
    id: raiz
    property string ruta: ""
    property string prefijo: ""                           // «de », «en »…: va delante y no se corta con la ruta
    readonly property string casa: String(StandardPaths.writableLocation(StandardPaths.HomeLocation)).replace(/^file:\/\//, "")
    readonly property string corta: casa !== "" && casa !== "/" && (ruta === casa || ruta.startsWith(casa + "/")) ? "~" + ruta.substring(casa.length) : ruta

    text: ruta === "" ? "" : prefijo + corta
    elide: Text.ElideLeft
    maximumLineCount: 1
    font: Kirigami.Theme.smallFont
    color: Kirigami.Theme.disabledTextColor
    Accessible.name: prefijo + ruta
    QQC2.ToolTip.text: ruta
    QQC2.ToolTip.visible: truncated && zona.hovered
    QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
    HoverHandler { id: zona }
}

// PanelTrabajo — el panel inferior de Escritura (F4), en tres grupos en vez de nueve pestañas en fila (modernización del
// 2026-12-24; R5: una barra de pestañas lleva como mucho cinco):
//   · Problemas: lo que hay que arreglar — del compilador, de la revisión de estilo y de la comprobación de sintaxis;
//   · Buscar: en todo el proyecto (y los usos de una etiqueta, una cita o una orden);
//   · Actividad: lo que la ventana hizo — el registro de LaTeX, la cola, el historial, la salida y el registro propio.
// Dentro de un grupo, sus hojas se eligen con un segundo selector, más pequeño. Cada grupo recuerda su última hoja.
// Las nueve vistas son las de siempre: llegan de Main.qml en `vistas` ({clave: Component}) y se cargan todas (la de
// buscar escucha a la ventana). Ofrece a VentanaStudio lo mismo que PanelInferior de gui-comun: `altoPreferido`,
// `altoMinimo` y `cerrar()`; no se usa aquel porque fija «Salida» y «Registro» como pestañas de primer nivel.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

QQC2.Control {
    id: panel

    property var consola
    property var vistas: ({})                              // compilador, revision, comprobacion, buscar, latex, cola, historial
    property int nProblemas: 0                             // errores y avisos de la última compilación: la cuenta del grupo
    property int altoPreferido: Kirigami.Units.gridUnit * 11
    property int altoMinimo: Kirigami.Units.gridUnit * 5
    signal cerrar()

    // los grupos y sus hojas, en orden; `orden` es el índice de cada hoja en la pila
    readonly property var grupos: [
        { clave: "problemas", texto: "Problemas", icono: "dialog-warning-symbolic", descripcion: "Lo que hay que arreglar: del compilador, del estilo y de la sintaxis",
          hojas: [{ clave: "compilador", texto: "Compilador", descripcion: "Errores y avisos de la última compilación, con su causa y su línea" },
                  { clave: "revision", texto: "Revisión", descripcion: "Estilo y LaTeX del archivo abierto, con reglas citadas (Ctrl+Alt+R)" },
                  { clave: "comprobacion", texto: "Comprobación", descripcion: "La sintaxis del archivo abierto, sin compilar" }] },
        { clave: "buscar", texto: "Buscar", icono: "edit-find-symbolic", descripcion: "Buscar y reemplazar en todo el proyecto",
          hojas: [{ clave: "buscar", texto: "Buscar en el proyecto" }] },
        { clave: "actividad", texto: "Actividad", icono: "view-history-symbolic", descripcion: "Lo que la ventana hizo: registros, cola e historial",
          hojas: [{ clave: "latex", texto: "Registro de LaTeX", descripcion: "El registro íntegro de la última compilación" },
                  { clave: "cola", texto: "Cola", descripcion: "Lo que compila ahora y lo pendiente" },
                  { clave: "historial", texto: "Historial", descripcion: "Cada compilación hecha desde la ventana" },
                  { clave: "salida", texto: "Salida", descripcion: "Lo que escriben los programas que la ventana corre" },
                  { clave: "aplicacion", texto: "Aplicación", descripcion: "El registro de la propia ventana, con la hora" }] }
    ]
    readonly property var orden: ["compilador", "revision", "comprobacion", "buscar", "latex", "cola", "historial", "salida", "aplicacion"]
    property string grupo: "problemas"
    property var ultimaHoja: ({ problemas: "compilador", buscar: "buscar", actividad: "latex" })
    readonly property string hoja: ultimaHoja[grupo]
    readonly property var grupoActual: grupos.find(g => g.clave === grupo)

    // muestra una hoja por su clave («revision», «cola»…) o un grupo por la suya («problemas»: su última hoja)
    function mostrar(clave) {
        const porGrupo = grupos.find(g => g.clave === clave)
        if (porGrupo && !porGrupo.hojas.some(h => h.clave === clave)) { grupo = clave; return }
        const g = grupos.find(x => x.hojas.some(h => h.clave === clave))
        if (!g) return
        const nueva = Object.assign({}, ultimaHoja); nueva[g.clave] = clave
        ultimaHoja = nueva
        grupo = g.clave
    }
    // los nombres de PanelInferior, para quien los traiga (los índices de las antiguas pestañas añadidas)
    function mostrarSalida() { mostrar("salida") }
    function mostrarRegistro() { mostrar("aplicacion") }
    function mostrarExtra(i) { mostrar(["compilador", "latex", "cola", "historial", "revision", "comprobacion", "buscar"][i] || "compilador") }

    implicitHeight: altoPreferido
    padding: 0
    readonly property bool oscuro: Kirigami.Theme.backgroundColor.hslLightness < 0.5
    Kirigami.Theme.colorSet: Kirigami.Theme.View
    Kirigami.Theme.inherit: false
    Accessible.name: "Panel inferior"
    background: Rectangle { color: Kirigami.Theme.backgroundColor }

    contentItem: ColumnLayout {
        spacing: 0
        QQC2.ToolBar {
            Layout.fillWidth: true
            position: QQC2.ToolBar.Header
            RowLayout {
                anchors.fill: parent
                spacing: Kirigami.Units.smallSpacing
                SelectorSegmentado {
                    objectName: "gruposInferior"
                    titulo: "Grupos del panel inferior"
                    compacto: true
                    opciones: panel.grupos.map(g => ({ clave: g.clave, texto: g.texto, icono: g.icono, descripcion: g.descripcion,
                                                       contador: g.clave === "problemas" && panel.nProblemas > 0 ? panel.nProblemas : "" }))
                    actual: panel.grupo
                    onElegida: clave => panel.grupo = clave
                }
                QQC2.ToolSeparator { visible: hojas.visible }
                SelectorSegmentado {
                    id: hojas
                    objectName: "hojasInferior"
                    titulo: "Vistas de " + (panel.grupoActual ? panel.grupoActual.texto : "")
                    visible: panel.grupoActual !== undefined && panel.grupoActual.hojas.length > 1
                    compacto: true
                    opciones: panel.grupoActual ? panel.grupoActual.hojas : []
                    actual: panel.hoja
                    onElegida: clave => panel.mostrar(clave)
                }
                Item { Layout.fillWidth: true }
                QQC2.ToolButton {
                    visible: panel.hoja === "salida" || panel.hoja === "aplicacion"
                    icon.name: "edit-clear-history"
                    text: panel.hoja === "salida" ? "Limpiar la salida" : "Limpiar el registro"
                    display: QQC2.AbstractButton.IconOnly
                    QQC2.ToolTip.text: text
                    QQC2.ToolTip.visible: hovered
                    Accessible.name: text
                    onClicked: {
                        if (!panel.consola) return
                        if (panel.hoja === "salida") panel.consola.salida.limpiar(); else panel.consola.registro.limpiar()
                    }
                }
                BotonCierre {
                    text: "Cerrar el panel (F4)"
                    onClicked: panel.cerrar()
                }
            }
        }

        StackLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            currentIndex: Math.max(0, panel.orden.indexOf(panel.hoja))

            Repeater {
                model: panel.orden.slice(0, 7)
                delegate: Loader {
                    required property string modelData
                    sourceComponent: panel.vistas[modelData] || null
                }
            }
            // la salida y el registro de la consola de la base, con VistaTexto (el resaltado de KSyntaxHighlighting si está)
            VistaTexto {
                id: salida
                texto: panel.consola ? panel.consola.salida.texto : ""
                definicion: "Bash"
                nombreAccesible: "Salida"
                mensajeVacio: "Sin salida todavía"
                iconoVacio: "utilities-terminal-symbolic"
                onTextoChanged: Qt.callLater(() => { salida.area.cursorPosition = salida.area.text.lastIndexOf("\n") + 1 })   // la última línea
            }
            VistaTexto {
                id: registro
                texto: panel.consola ? panel.consola.registro.textoConHora : ""
                nombreAccesible: "Registro de la aplicación"
                mensajeVacio: "Sin registro todavía"
                iconoVacio: "view-history-symbolic"
                onTextoChanged: Qt.callLater(() => { registro.area.cursorPosition = registro.area.text.lastIndexOf("\n") + 1 })
            }
        }
    }
}

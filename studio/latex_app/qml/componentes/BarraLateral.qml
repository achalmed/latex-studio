// BarraLateral — la columna izquierda, que cambia con la vista:
// · Proyectos: las categorías con proyectos (solo las que tienen información, R6), los recientes y las carpetas de
//   trabajo (las de omisión y las añadidas; «Añadir carpeta…» abre el diálogo de carpetas de KDE);
// · Escritura (el documento y su estado están en la barra de arriba): la versión que se compila, si el marco declara
//   varias, y cuatro pestañas: Archivos (principal, \input, .bib, configuración), Esquema (secciones, figuras, tablas,
//   etiquetas: un clic va a la línea), Citas (las entradas de los .bib: un clic va a la entrada; doble clic escribe
//   \cite{clave} en el cursor) y Datos (figuras con su miniatura, tablas y cifras de los paquetes del marco).
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun
import GuiComun.Diseno

QQC2.Control {
    id: raiz

    readonly property var p: studio.proyectos
    property int anchoPreferido: Kirigami.Units.gridUnit * 18
    property int anchoMinimo: Kirigami.Units.gridUnit * 11
    property bool plegado: false
    implicitWidth: anchoPreferido
    padding: 0

    signal abrirArchivo(string ruta, int linea)
    signal citar(string clave)
    signal insertarDatos(string texto)                 // una figura, tabla o cifra del paquete en el cursor
    signal insertarFigura(var figura)                  // una figura con texto alternativo obligatorio (insertarAlt; §1.22, C8.3)
    signal insertarSimbolo(string orden)               // una plantilla (el cursor, en `%|`)
    function mostrarPestana(i) { pestanas.currentIndex = i }
    signal actualizarDatos()                           // «Actualizar» de la pestaña Datos (la ventana confirma)

    Kirigami.Theme.colorSet: Kirigami.Theme.View
    Kirigami.Theme.inherit: false
    background: Rectangle { color: Kirigami.Theme.backgroundColor }

    contentItem: StackLayout {
        currentIndex: studio.interfaz.vista === "escritura" ? 1 : 0

        // ------------------------------------------------------------- Proyectos
        PanelNavegacion {
            id: navegacion
            actual: raiz.p.categoria
            secciones: [
                { titulo: "Proyectos", filas: raiz.p.categorias },
                { titulo: "Carpetas de trabajo", filas: studio.ajustes.carpetas.map(c => ({ nombre: "dir:" + c.ruta, texto: c.nombre + (c.existe ? "" : " (no existe)") + (c.activa ? "" : " (desactivada)"),
                                                                                              icono: c.existe ? "folder" : "folder-important", contador: "" }))
                                                      .concat([{ nombre: "accion:anadir", texto: "Añadir carpeta…", icono: "list-add", contador: "" }]) }
            ]
            onElegida: nombre => {
                if (nombre === "accion:anadir") studio.interfaz.pedir("anadir_carpeta", {})
                else if (nombre.startsWith("dir:")) studio.escritorio.mostrarEnDolphin(nombre.substring(4))
                else raiz.p.fijarCategoria(nombre)
                navegacion.actual = Qt.binding(() => raiz.p.categoria)
            }
        }

        // ------------------------------------------------------------- Escritura
        ColumnLayout {
            spacing: 0
            // la versión que se compila y se ve, si el marco produce varias de un mismo .tex (`versiones:` de su
            // latex-studio.yml): elegirla no escribe nada; la que compila F5 por omisión la fija «Configurar el documento»
            RowLayout {
                id: filaVersion
                readonly property var versiones: raiz.p.hayAbierto && raiz.p.abierto.versiones ? raiz.p.abierto.versiones : []
                Layout.fillWidth: true
                Layout.leftMargin: Kirigami.Units.smallSpacing
                Layout.rightMargin: Kirigami.Units.smallSpacing
                visible: versiones.length > 0
                QQC2.Label { text: "Versión"; font: Kirigami.Theme.smallFont }
                QQC2.ComboBox {
                    id: comboVersion
                    Layout.fillWidth: true
                    model: filaVersion.versiones
                    textRole: "nombre"
                    currentIndex: filaVersion.versiones.findIndex(v => v.clave === raiz.p.abierto.version)
                    Accessible.name: "Versión que se compila y se ve"
                    QQC2.ToolTip.text: "El documento declara: "
                                       + (filaVersion.versiones.find(v => v.clave === raiz.p.abierto.version_declarada) || {nombre: "—"}).nombre
                    QQC2.ToolTip.visible: hovered
                    QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                    onActivated: index => studio.proyectos.elegirVersion(filaVersion.versiones[index].clave)
                }
            }
            // las cuatro pestañas: el selector segmentado de la base (antes, una regleta de recuadros grises);
            // `currentIndex` lo conserva para quien la elige desde fuera (capturar.py)
            SelectorSegmentado {
                id: pestanas
                objectName: "pestanasLaterales"
                property int currentIndex: 0
                Layout.alignment: Qt.AlignHCenter
                Layout.topMargin: Kirigami.Units.smallSpacing
                Layout.bottomMargin: Kirigami.Units.smallSpacing
                titulo: "Barra lateral"
                compacto: true
                opciones: [{ clave: "0", texto: "Archivos" }, { clave: "1", texto: "Esquema" }, { clave: "2", texto: "Citas" }, { clave: "3", texto: "Datos" }, { clave: "4", texto: "Símbolos" }]
                actual: String(currentIndex)
                onElegida: clave => currentIndex = Number(clave)
            }
            StackLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                currentIndex: pestanas.currentIndex

                // archivos del proyecto
                ListView {
                    id: archivos
                    clip: true
                    model: raiz.p.archivos
                    Accessible.name: "Archivos del proyecto"
                    QQC2.ScrollBar.vertical: QQC2.ScrollBar {}
                    section.property: "tipo"
                    section.delegate: Kirigami.ListSectionHeader { required property string section; width: archivos.width; text: section === "principal" ? "Documento principal" : section === "incluido" ? "Incluidos" : section === "bibliografía" ? "Bibliografía" : "Configuración" }
                    delegate: QQC2.ItemDelegate {
                        id: filaArchivo
                        required property var model
                        width: archivos.width
                        text: model.relativa
                        icon.name: model.icono
                        highlighted: studio.editor.actual === model.ruta
                        hoverEnabled: true
                        topInset: 1
                        bottomInset: 1
                        leftInset: Kirigami.Units.smallSpacing
                        rightInset: Kirigami.Units.smallSpacing
                        leftPadding: Kirigami.Units.largeSpacing + Kirigami.Units.smallSpacing
                        background: FondoSeleccion { elegida: filaArchivo.highlighted; sobre: filaArchivo.hovered; pulsada: filaArchivo.pressed; foco: filaArchivo.visualFocus }
                        contentItem: RowLayout {
                            spacing: Kirigami.Units.smallSpacing + Kirigami.Units.smallSpacing / 2
                            Kirigami.Icon { source: filaArchivo.icon.name; implicitWidth: Kirigami.Units.iconSizes.small; implicitHeight: implicitWidth; opacity: 0.85 }
                            QQC2.Label { text: filaArchivo.text; Layout.fillWidth: true; elide: Text.ElideMiddle; font.weight: filaArchivo.highlighted ? Font.DemiBold : Font.Normal }
                        }
                        enabled: model.existe
                        onClicked: raiz.abrirArchivo(model.ruta, 0)
                        QQC2.ToolTip.text: model.ruta
                        QQC2.ToolTip.visible: hovered
                        QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                    }
                }

                // estructura
                ColumnLayout {
                    spacing: 0
                    Kirigami.SearchField {
                        Layout.fillWidth: true
                        Layout.margins: Kirigami.Units.smallSpacing
                        placeholderText: "Filtrar la estructura"
                        Accessible.name: placeholderText
                        onTextChanged: raiz.p.filtrarEstructura(text)
                    }
                    ListView {
                        id: esquema
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        model: raiz.p.esquema
                        Accessible.name: "Estructura del documento"
                        QQC2.ScrollBar.vertical: QQC2.ScrollBar {}
                        delegate: QQC2.ItemDelegate {
                            required property var model
                            width: esquema.width
                            leftPadding: Kirigami.Units.largeSpacing + Math.min(model.nivel, 5) * Kirigami.Units.gridUnit * 0.8
                            onClicked: raiz.abrirArchivo(model.archivo, model.linea)
                            contentItem: RowLayout {
                                spacing: Kirigami.Units.smallSpacing
                                Kirigami.Icon { visible: model.icono !== ""; source: model.icono; implicitWidth: Kirigami.Units.iconSizes.small; implicitHeight: implicitWidth; isMask: true; color: Kirigami.Theme.disabledTextColor }
                                QQC2.Label {
                                    Layout.fillWidth: true
                                    text: model.titulo
                                    elide: Text.ElideRight
                                    font.weight: model.tipo === "seccion" && model.nivel <= 1 ? Font.DemiBold : Font.Normal
                                    font.family: model.tipo === "etiqueta" ? Kirigami.Theme.fixedWidthFont.family : Kirigami.Theme.defaultFont.family
                                    color: model.tipo === "etiqueta" ? Kirigami.Theme.disabledTextColor : Kirigami.Theme.textColor
                                }
                            }
                            QQC2.ToolTip.text: model.archivo.split("/").pop() + ":" + model.linea + (model.etiqueta ? " · " + model.etiqueta : "")
                            QQC2.ToolTip.visible: hovered
                            QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                        }
                        Kirigami.PlaceholderMessage {
                            anchors.centerIn: parent
                            width: parent.width - Kirigami.Units.gridUnit * 2
                            visible: esquema.count === 0
                            text: raiz.p.hayAbierto ? "Sin secciones ni flotantes" : "Ningún proyecto"
                        }
                    }
                }

                // citas y datos: cada pestaña en su archivo
                PestanaCitas {
                    onCitar: clave => raiz.citar(clave)
                    onAbrirArchivo: (ruta, linea) => raiz.abrirArchivo(ruta, linea)
                    onInsertarDatos: texto => raiz.insertarDatos(texto)
                }

                PestanaDatos {
                    onInsertarDatos: texto => raiz.insertarDatos(texto)
                    onInsertarFigura: figura => raiz.insertarFigura(figura)
                    onActualizarDatos: raiz.actualizarDatos()
                }

                // los símbolos matemáticos (§1.30; PanelSimbolos de gui-comun 4.5)
                PanelSimbolos { controlador: studio.simbolos; onElegido: orden => raiz.insertarSimbolo(orden) }
            }
        }
    }
}

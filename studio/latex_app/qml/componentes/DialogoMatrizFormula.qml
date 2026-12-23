// DialogoMatrizFormula — Matemáticas › Matriz… (decisiones §1.30): filas y columnas, los delimitadores y cada celda; escribe
// el entorno de amsmath en el cursor. «Identidad» llena la diagonal. (La matriz de consistencia es otra: DialogoMatriz.)
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.Dialog {
    id: dialogo
    showCloseButton: false            // ya hay botones al pie
    signal insertar(string plantilla)
    title: "Matriz"
    padding: Kirigami.Units.largeSpacing
    preferredWidth: Kirigami.Units.gridUnit * 30
    standardButtons: Kirigami.Dialog.Cancel
    customFooterActions: [
        Kirigami.Action { text: "Identidad"; icon.name: "view-grid"; onTriggered: dialogo.identidad() },
        Kirigami.Action { text: "Insertar"; icon.name: "insert-text"; onTriggered: { const t = dialogo.latex(); dialogo.close(); dialogo.insertar(t) } }
    ]
    property var valores: ({})                         // "fila,columna": texto; sobrevive a cambiar el tamaño
    function abrir() { valores = ({}); open() }
    function identidad() {
        const v = {}
        for (let f = 0; f < filas.value; f++) for (let c = 0; c < columnas.value; c++) v[f + "," + c] = f === c ? "1" : "0"
        valores = v
    }
    function latex() {
        const e = tipos.model[tipos.currentIndex].clave, lineas = []
        for (let f = 0; f < filas.value; f++) {
            const fila = []
            for (let c = 0; c < columnas.value; c++) fila.push((valores[f + "," + c] || "").replace(/%/g, "%%"))
            lineas.push("  " + fila.join(" & "))
        }
        return "\\begin{" + e + "}\n" + lineas.join(" \\\\\n") + "\n\\end{" + e + "}%|"
    }

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing
        RowLayout {
            spacing: Kirigami.Units.smallSpacing
            QQC2.Label { text: "Filas" }
            QQC2.SpinBox { id: filas; from: 1; to: 10; value: 2; Accessible.name: "Filas" }
            QQC2.Label { text: "Columnas" }
            QQC2.SpinBox { id: columnas; from: 1; to: 10; value: 2; Accessible.name: "Columnas" }
            QQC2.ComboBox {
                id: tipos
                Layout.fillWidth: true
                textRole: "texto"
                Accessible.name: "Delimitadores"
                model: [{ clave: "pmatrix", texto: "( )  paréntesis" }, { clave: "bmatrix", texto: "[ ]  corchetes" }, { clave: "vmatrix", texto: "| |  determinante" },
                        { clave: "Vmatrix", texto: "‖ ‖  norma" }, { clave: "Bmatrix", texto: "{ }  llaves" }, { clave: "matrix", texto: "sin delimitadores" }]
            }
        }
        GridLayout {
            columns: columnas.value
            rowSpacing: Kirigami.Units.smallSpacing
            columnSpacing: Kirigami.Units.smallSpacing
            Repeater {
                model: filas.value * columnas.value
                delegate: QQC2.TextField {
                    required property int index
                    readonly property string clave: Math.floor(index / columnas.value) + "," + (index % columnas.value)
                    Layout.fillWidth: true
                    horizontalAlignment: Text.AlignHCenter
                    font.family: Kirigami.Theme.fixedWidthFont.family
                    text: dialogo.valores[clave] || ""
                    Accessible.name: "Fila " + (Math.floor(index / columnas.value) + 1) + ", columna " + (index % columnas.value + 1)
                    onTextEdited: dialogo.valores[clave] = text
                }
            }
        }
    }
}

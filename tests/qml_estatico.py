"""tests/qml_estatico.py — lectura estática del QML de la ventana para las reglas que se comprueban sin abrirla (R14:
todo control sin texto declara su nombre accesible).

Un «bloque» es `Tipo { … }` con sus llaves casadas; lo que hay dentro de un bloque hijo no cuenta como del padre."""

from __future__ import annotations

import re
from pathlib import Path

# los controles que no tienen un texto propio que un lector de pantalla pueda decir: piden `Accessible.name`
CAMPOS = ("QQC2.TextField", "QQC2.TextArea", "QQC2.SpinBox", "QQC2.ComboBox", "QQC2.Slider", "Kirigami.SearchField",
          "Kirigami.ActionTextField", "MouseArea")
# los botones lo piden si no llevan `text:` (un icono solo no se lee)
BOTONES = ("QQC2.ToolButton", "QQC2.Button", "QQC2.RoundButton", "QQC2.CheckBox", "QQC2.Switch", "QQC2.RadioButton")
_APERTURA = re.compile(r"(?<![\w.])((?:QQC2|Kirigami)\.\w+|MouseArea)\s*\{")


def sin_comentarios(texto: str) -> str:
    return "\n".join(re.sub(r"(?<![:\"'])//.*$", "", linea) for linea in texto.splitlines())


def bloques(texto: str):
    """(tipo, línea, cuerpo propio) de cada control: el cuerpo sin el de sus bloques hijos."""
    texto = sin_comentarios(texto)
    for m in _APERTURA.finditer(texto):
        nivel, i, propio = 1, m.end(), []
        while i < len(texto) and nivel:
            c = texto[i]
            if c == "{":
                nivel += 1
            elif c == "}":
                nivel -= 1
            elif nivel == 1:
                propio.append(c)
            i += 1
        yield m.group(1), texto.count("\n", 0, m.start()) + 1, "".join(propio)


def sin_nombre_accesible(qml: Path) -> list[str]:
    faltan = []
    for tipo, linea, cuerpo in bloques(qml.read_text(encoding="utf-8")):
        if "Accessible.name" in cuerpo or "Accessible.ignored" in cuerpo:
            continue
        if tipo in CAMPOS or (tipo in BOTONES and not re.search(r"(?<![\w.])text\s*:", cuerpo)):
            faltan.append(f"{qml.name}:{linea}: {tipo}")
    return faltan

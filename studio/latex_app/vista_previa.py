"""latex_app/vista_previa.py — compila solo un trozo (una fórmula, una tabla, un párrafo) y lo devuelve como imagen (sin Qt).

Con el preámbulo del documento principal, así sus órdenes, sus fuentes y su clase valen; en la caché, nunca junto a las
fuentes: el proyecto solo se lee (TEXINPUTS). LuaLaTeX, o el motor que el proyecto declare. Lo que TeXstudio llama
«Preview Selection». Las referencias y las citas salen como «??»: es un trozo, sin Biber ni segunda pasada.
"""

from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path

from latex_app.edicion_latex import enmascarar

PLAZO_S = 90
_MATE_SUELTA = re.compile(r"\\(?:frac|sum|int|sqrt|alpha|beta|begin\{(?:[pbvBV]?matrix|cases|aligned|split|array)\})|[_^]")


def preambulo(principal: str) -> str | None:
    """Lo anterior a `\\begin{document}` del principal; `None` si no lo tiene."""
    try:
        texto = Path(principal).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    m = re.search(r"\\begin\s*\{document\}", enmascarar(texto))
    return texto[:m.start()] if m else None


def como_formula(trozo: str) -> str:
    """Un trozo de matemáticas elegido sin sus `$` se compila como fórmula."""
    t = trozo.strip()
    limpio = enmascarar(t)
    if "$" not in limpio and "\\[" not in limpio and "\\(" not in limpio and _MATE_SUELTA.search(limpio) \
            and not re.search(r"\\begin\{(?!(?:[pbvBV]?matrix|cases|aligned|split|array)\})|\\(?:section|item|caption|label|text\w+|emph|cite|ref)\b", limpio):
        return "\\[\n" + t + "\n\\]"
    return trozo


def preparar(principal: str, trozo: str, cache: Path, rutas_tex: list[str] = (), motor: str = "lualatex") -> dict:
    """Escribe el documento del trozo en la caché: {carpeta, tex, pdf, argv, entorno} o {error}."""
    pre = preambulo(principal)
    if pre is None:
        return {"error": "El documento principal no tiene \\begin{document}: no hay preámbulo con que compilar el trozo."}
    clave = hashlib.sha256((principal + "\0" + pre + "\0" + trozo).encode()).hexdigest()[:16]
    carpeta = cache / "previa" / clave
    carpeta.mkdir(parents=True, exist_ok=True)
    tex = carpeta / "previa.tex"
    tex.write_text(pre + "\n\\begin{document}\n\\pagestyle{empty}\\thispagestyle{empty}\n" + como_formula(trozo) + "\n\\end{document}\n", encoding="utf-8")
    base = str(Path(principal).parent)
    rutas = [base] + [r.rstrip("/") + "//" for r in rutas_tex if r and os.path.isdir(r)]
    entorno = {"TEXINPUTS": ".:" + ":".join(rutas) + ":" + os.environ.get("TEXINPUTS", ""), "BIBINPUTS": f".:{base}:"}
    return {"carpeta": str(carpeta), "tex": str(tex), "pdf": str(carpeta / "previa.pdf"), "entorno": entorno,
            "argv": [motor, "-interaction=nonstopmode", "-halt-on-error", "-no-shell-escape", "previa.tex"]}


def error_de(registro: str) -> str:
    """La primera línea de error del registro («! Undefined control sequence.»), con lo que la sigue."""
    m = re.search(r"^! (.+)$(?:\n(?!!).*)*?\n(l\.\d+ .*)$", registro, re.M)
    if m:
        return f"{m[1]} {m[2]}"
    m = re.search(r"^! (.+)$", registro, re.M)
    return m[1] if m else ""

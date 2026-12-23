"""test_edicion_latex.py — las operaciones de edición de LaTeX y la comprobación de sintaxis, sin Qt.

`|` en el texto es el cursor y `«…»` lo elegido (las tablas, que llevan `|` propios, usan `¦`).
"""
import pytest

from latex_app import edicion_latex as el
from latex_app.comprobacion import comprobar


def leer(s, c="¦"):
    if "«" in s:
        i = s.index("«")
        s = s.replace("«", "", 1)
        f = s.index("»")
        return s.replace("»", "", 1), i, f
    i = s.index(c)
    return s.replace(c, "", 1), i, i


def pintar(t, i, f, c="¦"):
    return t[:i] + c + t[i:] if i == f else t[:i] + "«" + t[i:f] + "»" + t[f:]


TABLA = "\\begin{tabular}{lr}\n  \\toprule\n  a & 1 \\\\\n  \\midrule\n  b¦b & 22 \\\\\n  \\bottomrule\n\\end{tabular}\n"


@pytest.mark.parametrize("op, arg, antes, despues", [
    ("entorno.cerrar", "", "\\begin{center}\nhola¦", "\\begin{center}\nhola\n\\end{center}¦"),
    ("entorno.cerrar", "", "\\begin{a}\\begin{b}\\end{b}\n¦", "\\begin{a}\\begin{b}\\end{b}\n\\end{a}¦"),
    ("entorno.cerrar", "", "\\begin{a}\n\\emph{x¦", "\\begin{a}\n\\emph{x}¦"),
    ("entorno.renombrar", "align*", "\\begin{equation}\nx¦\n\\end{equation}", "\\begin{align*}\nx¦\n\\end{align*}"),
    ("entorno.estrella", "", "\\begin{figure}¦\\end{figure}", "\\begin{figure*}¦\\end{figure*}"),
    ("entorno.quitar", "", "a\n\\begin{center}\n  h¦i\n\\end{center}\nb", "a\n  h¦i\nb"),
    ("entorno.elegir", "", "\\begin{a}x¦\\end{a}", "\\begin{a}«x»\\end{a}"),
    ("entorno.elegir", "", "\\begin{a}«x»\\end{a}", "«\\begin{a}x\\end{a}»"),
    ("entorno.ir", "", "¦\\begin{a}x\\end{a}", "\\begin{a}x¦\\end{a}"),
    ("orden.quitar", "", "un \\textbf{gr¦an} día", "un gr¦an día"),
    ("orden.quitar", "", "\\textcolor{red}{a¦b}", "a¦b"),
    ("pegar.escapado", "50% de A&B_1", "¦", "50\\% de A\\&B\\_1¦"),
    ("etiqueta.renombrar", "fig:a\tfig:z", "\\label{fig:a}\\ref{fig:a}, \\cref{fig:b,fig:a} \\ref{fig:ab} % \\ref{fig:a}¦",
     "\\label{fig:z}\\ref{fig:z}, \\cref{fig:b,fig:z} \\ref{fig:ab} % \\ref{fig:a}¦"),
    ("bib.limpiar", "", "@book{a,\n  title = {T},\n  doi = {},\n  note = \"\",\n}¦", "@book{a,\n  title = {T},\n}¦"),
    ("fila.anadir", "", TABLA, TABLA.replace("¦", "").replace("22 \\\\\n", "22 \\\\\n   ¦& \\\\\n")),
    ("fila.anadir", "", "\\begin{matrix} a & b \\\\ c¦ & d \\end{matrix}", None),
    ("fila.quitar", "", TABLA, "\\begin{tabular}{lr}\n  \\toprule\n  ¦a & 1 \\\\\n  \\midrule\n  \\bottomrule\n\\end{tabular}\n"),
    ("columna.anadir", "", TABLA, "\\begin{tabular}{lrl}".replace("lrl", "llr") + "\n  \\toprule\n  a &  & 1 \\\\\n  \\midrule\n  bb & ¦ & 22 \\\\\n  \\bottomrule\n\\end{tabular}\n"),
    ("columna.quitar", "", TABLA, "\\begin{tabular}{r}\n  \\toprule\n  1 \\\\\n  \\midrule\n  ¦22 \\\\\n  \\bottomrule\n\\end{tabular}\n"),
    ("columna.mover", "1", TABLA, "\\begin{tabular}{rl}\n  \\toprule\n  1 & a \\\\\n  \\midrule\n  22 & ¦bb \\\\\n  \\bottomrule\n\\end{tabular}\n"),
    ("tabla.alinear", "", TABLA, "\\begin{tabular}{lr}\n  \\toprule\n  a  &  1 \\\\\n  \\midrule\n  ¦bb & 22 \\\\\n  \\bottomrule\n\\end{tabular}\n"),
])
def test_operacion(op, arg, antes, despues):
    r = el.OPERACIONES[op](*leer(antes), arg)
    assert r is not None
    if despues is not None:
        assert pintar(*r) == despues


def test_nueva_linea_cierra_el_entorno_recien_abierto():
    assert pintar(*el.nueva_linea(*leer("\\begin{itemize}¦"))) == "\\begin{itemize}\n  \\item ¦\n\\end{itemize}"
    assert pintar(*el.nueva_linea(*leer("  \\begin{tabular}{l{x}}¦\n"))) == "  \\begin{tabular}{l{x}}\n    ¦\n  \\end{tabular}\n"
    assert pintar(*el.nueva_linea(*leer("\\begin{center}¦\n\\end{center}"))) == "\\begin{center}\n¦\n\\end{center}"


def test_regla_se_pone_y_se_quita():
    una = el.tabla_regla(*leer(TABLA), "\\hline")
    assert "22 \\\\\n  \\hline\n  \\bottomrule" in una[0]
    otra = el.tabla_regla(*una, "\\hline")
    assert otra[0] == leer(TABLA)[0]


def test_multicolumn_se_estira_y_se_encoge():
    t = "\\begin{tabular}{lcr}\n  \\multicolumn{3}{c}{T} \\\\\n  a & b¦ & c \\\\\n\\end{tabular}"
    mas = el.columna_anadir(*leer(t))
    assert "\\multicolumn{4}" in mas[0] and "{lccr}" in mas[0]
    menos = el.columna_quitar(*mas)
    assert menos[0] == leer(t)[0]


@pytest.mark.parametrize("spec, n", [("lcr", 3), ("|l|c|r|", 3), ("@{}l@{ }p{3cm}@{}", 2), ("*{3}{c}l", 4), (">{\\bfseries}lX", 2),
                                     ("S[table-format=2.1]l", 2)])
def test_columnas_de(spec, n):
    assert len(el.columnas_de(spec)) == n


def test_los_ampersand_de_un_ejemplo_y_los_escapados_no_cuentan():
    t = "\\begin{tabular}{ll}\n a \\& b & {c & d} \\\\ % x & y\n\\end{tabular}"
    assert [len(f.celdas) for f in el.tabla_en(t, 30).filas][0] == 2


def test_enmascarar_conserva_posiciones():
    t = "a % b\n\\begin{verbatim}\n$ \\begin{x}\n\\end{verbatim}\n\\verb|$|\\% c"
    m = el.enmascarar(t)
    assert len(m) == len(t) and m.count("\n") == t.count("\n")
    assert "$" not in m and "\\begin{x}" not in m and "\\end{verbatim}" in m and m.endswith("\\% c")


@pytest.mark.parametrize("texto, tipo, valor", [("ver \\ref{fig:a¦}", "etiqueta", "fig:a"), ("\\parencite[p.~3]{x,y¦z}", "cita", "yz"),
                                                ("\\input{cap¦/uno}", "archivo", "cap/uno"), ("\\usepackage{book¦tabs}", "paquete", "booktabs"),
                                                ("\\tex¦tbf", "orden", "textbf"), ("hola¦", "", "")])
def test_en_cursor(texto, tipo, valor):
    t, i, _ = leer(texto)
    r = el.en_cursor(t, i)
    assert (r["tipo"], r["valor"]) == (tipo, valor)


def test_prosa_deja_solo_las_palabras():
    t = "\\section{Uno dos} $x$ \\cite{a} \\emph{tres} % cuatro"
    assert el.prosa(t).split() == ["Uno", "dos", "tres"]
    assert len(el.prosa(t)) == len(t)


def titulos(texto, **k):
    return [(h["linea"], h["nivel"], h["titulo"]) for h in comprobar(texto, **k)]


def test_un_documento_sano_no_tiene_hallazgos():
    t = ("\\documentclass{article}\n\\begin{document}\n\\begin{figure}\\caption{A}\\label{f}\\end{figure}\n\\ref{f} \\cite[p. 1]{k} vale \\$5 y $x$\n"
         "\\begin{tabular}{l*{2}{r}}\na & b & c \\\\ \\hline\n\\end{tabular}\n\\end{document}\n")
    assert comprobar(t, etiquetas=set(), claves={"k"}) == []


@pytest.mark.parametrize("texto, linea, parte", [
    ("a\n\\begin{x}", 2, "«x» no se cierra"), ("\\end{x}", 1, "sin su \\begin"), ("\\emph{a", 1, "no se cierra"), ("a}", 1, "Sobra una llave"),
    ("uno $x dos\n\ntres", 1, "«$» no se cierra"), ("\\ref{no}", 1, "No hay ninguna \\label{no}"), ("\\cite{no}", 1, "no está en los .bib"),
    ("\\label{a}\n\\label{a}", 2, "repetida"), ("\\begin{tabular}{l}\na & b \\\\\n\\end{tabular}", 2, "2 celdas y la tabla 1 columna"),
    ("\\begin{figure}\n\\label{a}\\caption{A}\n\\end{figure}", 2, "antes de \\caption"),
])
def test_hallazgos(texto, linea, parte):
    hs = comprobar(texto, etiquetas=set(), claves=set())
    assert any(h["linea"] == linea and parte in h["titulo"] for h in hs), hs


def test_archivo_incluido_que_falta(tmp_path):
    (tmp_path / "si.tex").write_text("x")
    assert titulos("\\input{si}\n\\input{no}", carpetas=[str(tmp_path)]) == [(2, "aviso", "No se encuentra «no»")]


def test_la_muestra_no_da_falsos_errores():
    """Los proyectos de muestra compilan: la comprobación no puede encontrar errores en ellos."""
    from pathlib import Path
    muestra = Path(__file__).resolve().parents[1] / "studio" / "ejemplo" / "proyectos"
    for tex in muestra.rglob("*.tex"):
        t = tex.read_text(encoding="utf-8")
        assert [h for h in comprobar(t) if h["nivel"] == "error"] == [], tex

"""latex_app/ordenes.py — los menús LaTeX, Matemáticas, Tablas y Bibliografía, como tablas (sin Qt). Cada fila es (nombre,
texto, icono, atajo, operación, argumento[, descripción]); un submenú, (título, filas); «|», un separador. Las registra
`gui_comun.acciones_edicion.ordenes` en `Acciones` y las atiende una sola petición, `operar`.

En una plantilla, `%s` es lo elegido, `%|` el cursor y `%%` un «%» (`gui_comun.edicion.plantilla`).
"""

from __future__ import annotations


def _p(nombre: str, texto: str, plantilla: str, icono: str = "", atajo: str | None = None, descripcion: str = "") -> tuple:
    visible = plantilla.replace("%|", "").replace("%s", "…").replace("%%", "%").strip()
    return (nombre, texto, icono, atajo, "plantilla", plantilla, descripcion or " ".join(visible.split())[:90])


def _entorno(nombre: str, texto: str, entorno: str, dentro: str = "%s%|", opciones: str = "", icono: str = "") -> tuple:
    return _p(nombre, texto, f"\\begin{{{entorno}}}{opciones}\n  {dentro}\n\\end{{{entorno}}}\n", icono)


LATEX = [
    ("&Secciones", [_p("latex.parte", "&Parte", "\\part{%s%|}"), _p("latex.capitulo", "&Capítulo", "\\chapter{%s%|}"),
                    _p("latex.seccion", "&Sección", "\\section{%s%|}"), _p("latex.subseccion", "S&ubsección", "\\subsection{%s%|}"),
                    _p("latex.subsubseccion", "Subsu&bsección", "\\subsubsection{%s%|}"), _p("latex.parrafo", "Párra&fo con título", "\\paragraph{%s%|}"),
                    "|", _p("latex.apendice", "&Apéndices desde aquí", "\\appendix\n%|")]),
    ("&Formato", [("latex.negrita", "&Negrita", "format-text-bold", "Ctrl+Alt+B", "alternar", "\\textbf{|}", "\\textbf{…}; otra vez, lo quita"),
                  ("latex.enfasis", "É&nfasis", "format-text-italic", "Ctrl+Alt+K", "alternar", "\\emph{|}", "\\emph{…}; otra vez, lo quita"),
                  ("latex.cursiva", "&Cursiva", "format-text-italic", None, "alternar", "\\textit{|}"),
                  ("latex.subrayado", "&Subrayado", "format-text-underline", None, "alternar", "\\underline{|}"),
                  ("latex.versalitas", "&Versalitas", "", None, "alternar", "\\textsc{|}"),
                  ("latex.maquina", "&Máquina de escribir", "format-text-code", None, "alternar", "\\texttt{|}"),
                  ("latex.palo_seco", "&Palo seco", "", None, "alternar", "\\textsf{|}"),
                  ("latex.superindice", "Superín&dice", "format-text-superscript", None, "alternar", "\\textsuperscript{|}"),
                  ("latex.subindice", "Subíndic&e", "format-text-subscript", None, "alternar", "\\textsubscript{|}"),
                  _p("latex.color", "C&olor", "\\textcolor{%|}{%s}", "color-picker"),
                  "|", ("latex.comillas", "Comillas &españolas", "", None, "alternar", "«|»"),
                  ("latex.enquote", "Comillas de csquotes", "", None, "alternar", "\\enquote{|}")]),
    ("&Tamaño", [(f"latex.tam_{o}", t, "", None, "alternar", "{\\" + o + " |}") for o, t in (
        ("tiny", "Diminuto"), ("scriptsize", "Muy pequeño"), ("footnotesize", "De nota"), ("small", "Pequeño"), ("normalsize", "Normal"),
        ("large", "Grande"), ("Large", "Más grande"), ("LARGE", "Muy grande"), ("huge", "Enorme"), ("Huge", "El mayor"))]),
    ("&Listas", [_entorno("latex.itemize", "Con &viñetas", "itemize", "\\item %s%|", icono="format-list-unordered"),
                 _entorno("latex.enumerate", "&Numerada", "enumerate", "\\item %s%|", icono="format-list-ordered"),
                 _entorno("latex.description", "&Descriptiva", "description", "\\item[%|] %s"),
                 _p("latex.item", "&Elemento", "\\item %s%|")]),
    ("&Entornos", [_entorno("latex.figure", "&Figura", "figure", "\\centering\n  \\includegraphics[width=0.8\\linewidth]{%|}\n  \\caption{%s}\n  \\label{fig:}", "[htbp]", "insert-image"),
                   _entorno("latex.table", "&Tabla", "table", "\\centering\n  \\caption{%|}\n  \\label{tab:}\n  %s", "[htbp]", "insert-table"),
                   _entorno("latex.center", "&Centrado", "center", icono="format-justify-center"),
                   _entorno("latex.flushleft", "A la &izquierda", "flushleft", icono="format-justify-left"),
                   _entorno("latex.flushright", "A la &derecha", "flushright", icono="format-justify-right"),
                   _entorno("latex.quote", "Cita &breve", "quote", icono="format-text-blockquote"), _entorno("latex.quotation", "Cita &larga", "quotation"),
                   _entorno("latex.abstract", "&Resumen", "abstract"), _entorno("latex.minipage", "&Minipágina", "minipage", opciones="{0.48\\linewidth}"),
                   _p("latex.verbatim", "&Literal (verbatim)", "\\begin{verbatim}\n%s%|\n\\end{verbatim}\n", "format-text-code"),
                   _p("latex.lstlisting", "Códi&go (listings)", "\\begin{lstlisting}[language=%|]\n%s\n\\end{lstlisting}\n", "code-context")]),
    ("&Referencias", [_p("latex.label", "&Etiqueta", "\\label{%s%|}", "tag"), _p("latex.ref", "&Referencia", "\\ref{%s%|}", "insert-link"),
                      _p("latex.cref", "Referencia con su &nombre", "\\cref{%s%|}"), _p("latex.pageref", "&Página de una etiqueta", "\\pageref{%s%|}"),
                      _p("latex.footnote", "Nota al &pie", "\\footnote{%s%|}"), _p("latex.url", "&Dirección web", "\\url{%s%|}"),
                      _p("latex.href", "En&lace con texto", "\\href{%|}{%s}")]),
    ("Es&pacios y saltos", [_p("latex.newline", "Salto de &línea", "\\\\\n%|"), _p("latex.newpage", "&Página nueva", "\\newpage\n%|"),
                            _p("latex.clearpage", "Página nueva con las &figuras pendientes", "\\clearpage\n%|"),
                            _p("latex.noindent", "Sin &sangría", "\\noindent %|"), _p("latex.medskip", "Espacio &medio", "\\medskip\n%|"),
                            _p("latex.bigskip", "Espacio &grande", "\\bigskip\n%|"), _p("latex.vspace", "Espacio &vertical", "\\vspace{%|}"),
                            _p("latex.hspace", "Espacio &horizontal", "\\hspace{%|}"), _p("latex.nbsp", "Espacio &que no se parte", "~%|")]),
    ("&Documento", [_p("latex.maketitle", "&Título", "\\maketitle\n%|"), _p("latex.toc", "Índice &general", "\\tableofcontents\n%|"),
                    _p("latex.lof", "Índice de &figuras", "\\listoffigures\n%|"), _p("latex.lot", "Índice de &tablas", "\\listoftables\n%|"),
                    _p("latex.input", "&Incluir un archivo", "\\input{%s%|}"), _p("latex.usepackage", "&Paquete", "\\usepackage{%s%|}"),
                    _p("latex.newcommand", "&Orden nueva", "\\newcommand{\\orden%|}[1]{%s}"), "|",
                    ("latex.magico_programa", "Comentario mágico: compilar con L&uaLaTeX", "", None, "magico", "program\tlualatex", "% !TEX program = lualatex en la primera línea")]),
]
ENTORNO = [
    ("latex.cerrar", "&Cerrar el entorno o la llave", "dialog-ok-apply", "Alt+Return", "entorno.cerrar", "", "Escribe el \\end (o la «}») que falta en el cursor"),
    ("latex.entorno_elegir", "&Elegir su contenido", "", None, "entorno.elegir", "", "Otra vez: el entorno entero, y luego el que lo contiene"),
    ("latex.entorno_ir", "&Ir del \\begin al \\end", "", None, "entorno.ir", ""),
    ("latex.entorno_estrella", "Con o sin &asterisco", "", None, "entorno.estrella", "", "equation ↔ equation*, figure ↔ figure*"),
    ("latex.entorno_quitar", "&Quitar el entorno (deja lo de dentro)", "", None, "entorno.quitar", ""),
    ("latex.orden_quitar", "Quitar la &orden (deja su argumento)", "", None, "orden.quitar", "", "\\emph{algo} → algo"),
    ("latex.escapar", "E&scapar los caracteres especiales de lo elegido", "", None, "escapar", ""),
]


def _delim(nombre: str, texto: str, a: str, b: str) -> tuple:
    return _p(nombre, texto, f"\\left{a} %s%| \\right{b}")


MATEMATICAS = [
    ("&Fórmula", [("mate.linea", "En la &línea", "formula", "Ctrl+Shift+N", "alternar", "$|$", "$…$"),
                  _p("mate.centrada", "&Centrada sin número", "\\[\n  %s%|\n\\]\n"), "|",
                  _entorno("mate.equation", "Con &número", "equation"), _entorno("mate.align", "&Alineada", "align", "%s%| &= "),
                  _entorno("mate.gather", "&Varias centradas", "gather"), _entorno("mate.multline", "&Partida en líneas", "multline"),
                  _entorno("mate.cases", "Por casos", "cases", "%s%| & \\text{si } \\\\\n   & \\text{si no}"),
                  _entorno("mate.split", "Partida dentro de otra", "split", "%s%| &= ")]),
    ("F&racciones y raíces", [_p("mate.frac", "&Fracción", "\\frac{%s%|}{}", "", "Ctrl+Alt+Q"), _p("mate.dfrac", "Fracción &grande", "\\dfrac{%s%|}{}"),
                              _p("mate.tfrac", "Fracción &pequeña", "\\tfrac{%s%|}{}"), _p("mate.binom", "&Combinatorio", "\\binom{%s%|}{}"),
                              _p("mate.sqrt", "&Raíz cuadrada", "\\sqrt{%s%|}"), _p("mate.sqrtn", "Raíz &n-ésima", "\\sqrt[%|]{%s}")]),
    ("&Índices", [_p("mate.sup", "&Superíndice", "^{%s%|}"), _p("mate.sub", "S&ubíndice", "_{%s%|}"), _p("mate.supsub", "&Los dos", "_{%|}^{%s}"),
                  _p("mate.overset", "&Encima", "\\overset{%|}{%s}"), _p("mate.underset", "&Debajo", "\\underset{%|}{%s}"),
                  _p("mate.overbrace", "Llave encima", "\\overbrace{%s%|}^{}"), _p("mate.underbrace", "Llave debajo", "\\underbrace{%s%|}_{}")]),
    ("&Operadores", [_p("mate.sum", "&Suma", "\\sum_{%|}^{} "), _p("mate.prod", "&Producto", "\\prod_{%|}^{} "), _p("mate.int", "&Integral", "\\int_{%|}^{} \\,dx"),
                     _p("mate.lim", "&Límite", "\\lim_{%| \\to } "), _p("mate.partial", "&Derivada parcial", "\\frac{\\partial %s%|}{\\partial }"),
                     _p("mate.deriv", "Deri&vada", "\\frac{d %s%|}{d }")]),
    ("F&unciones", [_p(f"mate.f_{o}", o if t is None else t, f"\\{o} %|") for o, t in (
        ("log", None), ("ln", None), ("exp", None), ("sin", None), ("cos", None), ("tan", None), ("max", None), ("min", None), ("sup", None), ("inf", None),
        ("det", None), ("dim", None), ("ker", None), ("Pr", None))]),
    ("&Delimitadores", [_delim("mate.d_par", "( … )", "(", ")"), _delim("mate.d_cor", "[ … ]", "[", "]"), _delim("mate.d_lla", "{ … }", "\\{", "\\}"),
                        _delim("mate.d_abs", "| … |", "|", "|"), _delim("mate.d_norma", "‖ … ‖", "\\|", "\\|"), _delim("mate.d_ang", "⟨ … ⟩", "\\langle", "\\rangle"),
                        _delim("mate.d_piso", "⌊ … ⌋", "\\lfloor", "\\rfloor"), _delim("mate.d_techo", "⌈ … ⌉", "\\lceil", "\\rceil"),
                        _delim("mate.d_eval", "… |  (evaluada en)", ".", "|_{}")]),
    ("&Acentos", [_p(f"mate.a_{o}", t, f"\\{o}{{%s%|}}") for o, t in (
        ("hat", "x̂  hat"), ("widehat", "Sombrero ancho"), ("bar", "x̄  bar"), ("overline", "Raya encima"), ("tilde", "x̃  tilde"), ("widetilde", "Tilde ancha"),
        ("vec", "x⃗  vec"), ("dot", "ẋ  dot"), ("ddot", "ẍ  ddot"), ("underline", "Raya debajo"))]),
    ("&Letras", [_p(f"mate.l_{o}", t, f"\\{o}{{%s%|}}") for o, t in (
        ("mathbb", "ℝ  de pizarra"), ("mathcal", "𝓛  caligráfica"), ("mathfrak", "𝔤  gótica"), ("mathbf", "𝐱  negrita"), ("boldsymbol", "𝛃  negrita de símbolos"),
        ("mathrm", "Recta"), ("mathsf", "De palo seco"), ("text", "Texto dentro de la fórmula"), ("operatorname", "Nombre de un operador"))]),
    ("&Espacios", [_p("mate.e_fino", "&Fino  \\,", "\\,%|"), _p("mate.e_medio", "&Medio  \\:", "\\:%|"), _p("mate.e_grueso", "&Grueso  \\;", "\\;%|"),
                   _p("mate.e_quad", "&Cuadratín  \\quad", "\\quad %|"), _p("mate.e_qquad", "&Doble  \\qquad", "\\qquad %|"), _p("mate.e_neg", "&Negativo  \\!", "\\!%|")]),
]
TABLAS = [
    ("tabla.fila_debajo", "Añadir una &fila debajo", "edit-table-insert-row-below", "Ctrl+Alt+Return", "fila.anadir", ""),
    ("tabla.fila_encima", "Añadir una fila &encima", "edit-table-insert-row-above", None, "fila.anadir", "arriba"),
    ("tabla.fila_duplicar", "&Duplicar la fila", "edit-duplicate", None, "fila.duplicar", ""),
    ("tabla.fila_quitar", "&Quitar la fila", "edit-table-delete-row", None, "fila.quitar", ""), "|",
    ("tabla.columna_derecha", "Añadir una &columna a la derecha", "edit-table-insert-column-right", None, "columna.anadir", "", "También en la especificación y en los \\multicolumn"),
    ("tabla.columna_izquierda", "Añadir una columna a la &izquierda", "edit-table-insert-column-left", None, "columna.anadir", "izquierda"),
    ("tabla.columna_mover_der", "Mover la columna a la de&recha", "go-next", None, "columna.mover", "1"),
    ("tabla.columna_mover_izq", "Mover la columna a la i&zquierda", "go-previous", None, "columna.mover", "-1"),
    ("tabla.columna_quitar", "Quitar la c&olumna", "edit-table-delete-column", None, "columna.quitar", ""), "|",
    ("tabla.alinear", "&Alinear los «&&» en columnas", "format-justify-fill", "Ctrl+Alt+L", "tabla.alinear", "", "Solo el código: el PDF no cambia"),
    ("&Regla debajo de la fila", [("tabla.midrule", "\\midrule (&booktabs)", "", None, "tabla.regla", "\\midrule", "Otra vez, la quita"),
                                  ("tabla.toprule", "\\toprule", "", None, "tabla.regla", "\\toprule"),
                                  ("tabla.bottomrule", "\\bottomrule", "", None, "tabla.regla", "\\bottomrule"),
                                  ("tabla.hline", "\\hline", "", None, "tabla.regla", "\\hline")]),
    _p("tabla.multicolumn", "Celda de &varias columnas", "\\multicolumn{%|}{c}{%s}"),
    _p("tabla.multirow", "Celda de varias filas (multirow)", "\\multirow{%|}{*}{%s}"),
]
CITAR = [_p(f"cita.{o}", t, f"\\{o}{{%s%|}}") for o, t in (
    ("cite", "&Simple"), ("parencite", "Entre &paréntesis"), ("textcite", "En el &texto"), ("footcite", "En &nota al pie"), ("citeauthor", "Solo el &autor"),
    ("citeyear", "Solo el añ&o"), ("nocite", "Sin citar, pero en la &lista"))] + ["|", _p("cita.printbibliography", "La &bibliografía", "\\printbibliography\n%|")]
_ENTRADAS = (
    ("article", "&Artículo", "author title journaltitle date volume number pages doi"), ("book", "&Libro", "author title date publisher location edition isbn"),
    ("incollection", "&Capítulo de libro", "author title editor booktitle date publisher pages"), ("inproceedings", "&Ponencia", "author title booktitle date pages"),
    ("report", "&Informe", "author title type institution date url"), ("thesis", "&Tesis", "author title type institution date"),
    ("online", "Página &web", "author title date url urldate"), ("dataset", "Conjunto de &datos", "author title date publisher version doi"),
    ("legislation", "&Norma", "title number date url"), ("misc", "&Otro", "author title date note"))


def _entrada(tipo: str, campos: str) -> str:
    c = campos.split()
    ancho = max(map(len, c))
    return f"@{tipo}{{%|,\n" + "".join(f"  {x.ljust(ancho)} = {{}},\n" for x in c) + "}\n"


ENTRADAS = [_p(f"bib.{t}", texto, _entrada(t, campos), descripcion=f"@{t} con sus campos: {', '.join(campos.split())}") for t, texto, campos in _ENTRADAS]
LIMPIAR_BIB = [("bib.limpiar", "&Quitar los campos vacíos", "edit-clear", None, "bib.limpiar", "", "Del .bib abierto")]

FRAGMENTOS = [
    {"nombre": "Figura", "disparador": "fig", "texto": "\\begin{figure}[htbp]\n  \\centering\n  \\includegraphics[width=0.8\\linewidth]{%|}\n  \\caption{}\n  \\label{fig:}\n\\end{figure}\n"},
    {"nombre": "Tabla con booktabs", "disparador": "tab", "texto": "\\begin{table}[htbp]\n  \\centering\n  \\caption{%|}\n  \\label{tab:}\n  \\begin{tabular}{lrr}\n    \\toprule\n     &  &  \\\\\n    \\midrule\n     &  &  \\\\\n    \\bottomrule\n  \\end{tabular}\n\\end{table}\n"},
    {"nombre": "Ecuación con número", "disparador": "ec", "texto": "\\begin{equation}\n  %|\n  \\label{eq:}\n\\end{equation}\n"},
    {"nombre": "Ecuaciones alineadas", "disparador": "ali", "texto": "\\begin{align}\n  %| &=  \\\\\n   &= \n\\end{align}\n"},
    {"nombre": "Lista con viñetas", "disparador": "item", "texto": "\\begin{itemize}\n  \\item %|\n\\end{itemize}\n"},
    {"nombre": "Lista numerada", "disparador": "enum", "texto": "\\begin{enumerate}\n  \\item %|\n\\end{enumerate}\n"},
    {"nombre": "Regresión lineal", "disparador": "reg", "texto": "y_i = \\beta_0 + \\beta_1 x_i + %|\\varepsilon_i"},
    {"nombre": "Dos figuras lado a lado", "disparador": "fig2", "texto": "\\begin{figure}[htbp]\n  \\centering\n  \\begin{minipage}{0.48\\linewidth}\n    \\includegraphics[width=\\linewidth]{%|}\n    \\caption{}\n    \\label{fig:}\n  \\end{minipage}\\hfill\n  \\begin{minipage}{0.48\\linewidth}\n    \\includegraphics[width=\\linewidth]{}\n    \\caption{}\n    \\label{fig:}\n  \\end{minipage}\n\\end{figure}\n"},
]

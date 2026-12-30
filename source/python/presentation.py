from base64 import b64encode
from io import BytesIO

import matplotlib as mpl
import matplotlib.pyplot as plt
import seaborn as sns
from IPython.display import HTML, display

INK = "#143A50"
CONDITIONS = {"accurate": "#087477", "vague": "#B85432"}


def publication_table(frame, headings=None, digits=3):
    table = frame.copy()
    if headings is not None:
        table.columns = headings

    def significance(value):
        return "< .001" if value < 0.001 else f"{value:.4f}"

    format_number = f"{{:.{digits}f}}".format
    formats = {
        column: significance if column in {"p", "q"} else format_number
        for column in table.select_dtypes(include="float")
    }
    body = table.to_html(index=False, border=0, formatters=formats)
    styles = """
    .trust-table {overflow-x:auto; margin:8px 0 18px; max-width:100%}
    .trust-table table {font:14px/1.45 sans-serif; width:100%; border-collapse:collapse;
        color:#193447; background:white; font-variant-numeric:tabular-nums}
    .trust-table table :is(th,td) {padding:6px 10px; text-align:right; border:0}
    .trust-table table th {background:#12475a; color:white; font-weight:600}
    .trust-table table :is(th,td):first-child {text-align:left}
    .trust-table table tbody tr:nth-child(odd) {background:white}
    .trust-table table tbody tr:nth-child(even) {background:#f2f7f8}
    """
    display(HTML(f'<div class="trust-table"><style>{styles}</style>{body}</div>'))


def chart_theme():
    theme = dict(sns.axes_style("whitegrid"))
    theme.update(sns.plotting_context("notebook", font_scale=1.1))
    theme.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 12,
            "axes.labelsize": 12,
            "axes.labelpad": 11,
            "axes.labelcolor": INK,
            "text.color": INK,
            "xtick.color": INK,
            "ytick.color": INK,
            "axes.grid.axis": "x",
            "grid.color": "#DBE6E9",
            "grid.linewidth": 0.8,
            "axes.axisbelow": True,
            "svg.hashsalt": "ai-trust",
            "svg.fonttype": "path",
        }
    )
    return mpl.rc_context(theme)


def show_chart(figure, description, *, preview=True):
    sns.despine(fig=figure, left=True, bottom=True)
    figure.axes[0].tick_params(length=0, pad=7)
    svg, png = BytesIO(), BytesIO()
    try:
        figure.savefig(svg, format="svg", metadata={"Date": None})
        if not preview:
            return svg.getvalue()
        figure.savefig(png, format="png", dpi=320)
    finally:
        plt.close(figure)
    width, height = (round(inches * 96) for inches in figure.get_size_inches())
    formats = {
        "image/svg+xml": svg.getvalue().decode("utf-8"),
        "image/png": b64encode(png.getvalue()).decode("ascii"),
        "text/plain": description,
    }
    size = {"width": width, "height": height, "alt": description}
    display(formats, raw=True, metadata={"image/svg+xml": size, "image/png": size})
    return svg.getvalue()

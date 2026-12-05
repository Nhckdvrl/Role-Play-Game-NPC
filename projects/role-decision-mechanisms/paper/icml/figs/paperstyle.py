"""Shared plotting style for the paper (matches the TikZ palette in tikz/palette.tex; validated with the dataviz validator)."""
import matplotlib as mpl

INK = "#222222"; INK2 = "#6B6B6B"; RULE = "#D9D4CC"; GRID = "#ECE8E2"; PAPER = "#FAF8F5"
BASE = "#8C8681"      # base models (reference)
CHAR = "#C0582D"      # character perspective; arms trained on actions
WORLD = "#3A4A5C"     # world perspective
BELIEF = "#4E9A6B"    # arm trained on beliefs
FINAL = "#2B5FA8"     # task-contrasted arm
NAT = "#B8902A"       # natural-narrative gold data


def setup():
    mpl.rcParams.update({
        "font.family": "sans-serif", "font.sans-serif": ["Nimbus Sans", "Helvetica", "Arial", "DejaVu Sans"],
        "mathtext.fontset": "custom", "mathtext.rm": "Nimbus Sans", "mathtext.it": "Nimbus Sans:italic", "font.size": 7, "axes.titlesize": 7.5, "axes.labelsize": 7, "xtick.labelsize": 6.5,
        "ytick.labelsize": 6.5, "legend.fontsize": 6.5, "axes.linewidth": 0.5, "axes.edgecolor": "#8A8580",
        "axes.labelcolor": INK, "xtick.color": "#5A5650", "ytick.color": "#5A5650", "text.color": INK,
        "xtick.major.width": 0.5, "ytick.major.width": 0.5, "xtick.major.size": 2, "ytick.major.size": 2,
        "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.titlepad": 4, "legend.frameon": False, "pdf.fonttype": 42, "savefig.bbox": "tight", "savefig.pad_inches": 0.01,
        "lines.linewidth": 1.0, "figure.dpi": 150})


def grid(ax, axis="x"):
    ax.grid(axis=axis, color=GRID, lw=0.6, zorder=0); ax.set_axisbelow(True)

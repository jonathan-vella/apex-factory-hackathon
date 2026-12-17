"""WAF pillar score chart for the university Step 2 assessment."""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.environ.get("APEX_DIAGRAMS_ROOT") or os.environ.get("APEX_PLUGIN_ROOT")
COPILOT_HOME = Path(os.environ.get("COPILOT_HOME", Path.home() / ".copilot"))
CANDIDATES = [
    *([Path(ROOT) / "skills/apex-python-diagrams/scripts",
       Path(ROOT) / "plugins/apex-diagrams/skills/apex-python-diagrams/scripts",
       Path(ROOT).parent / "apex-diagrams/skills/apex-python-diagrams/scripts"] if ROOT else []),
    *sorted((COPILOT_HOME / "installed-plugins").glob("*/apex-diagrams/skills/apex-python-diagrams/scripts")),
    *sorted((Path.home() / ".copilot/installed-plugins").glob("*/apex-diagrams/skills/apex-python-diagrams/scripts")),
    Path("plugins/apex-diagrams/skills/apex-python-diagrams/scripts"),
]
try:
    SCRIPTS = next(path for path in CANDIDATES if path.is_dir())
except StopIteration as exc:
    raise RuntimeError("Install apex-diagrams@apex-plugins or set APEX_DIAGRAMS_ROOT.") from exc
sys.path.insert(0, str(SCRIPTS.resolve()))
from diagram_io import save_figure  # noqa: E402

SCORES = {
    "Security": 8.0,
    "Reliability": 4.0,
    "Performance Efficiency": 6.0,
    "Cost Optimization": 7.0,
    "Operational Excellence": 7.0,
}

PILLAR_COLORS = {
    "Security": "#C00000",
    "Reliability": "#107C10",
    "Performance Efficiency": "#FF8C00",
    "Cost Optimization": "#FFB900",
    "Operational Excellence": "#8764B8",
}


def main() -> None:
    pillars = list(SCORES)
    values = [SCORES[p] for p in pillars]
    colors = [PILLAR_COLORS[p] for p in pillars]

    fig, ax = plt.subplots(figsize=(10, 4))
    fig.patch.set_facecolor("#F8F9FA")
    ax.set_facecolor("#F8F9FA")

    bars = ax.barh(pillars, values, color=colors, height=0.55, edgecolor="white", linewidth=1.2)
    for bar, val in zip(bars, values):
        ax.text(val - 0.3, bar.get_y() + bar.get_height() / 2, f"{val:.1f}", va="center",
                ha="right", fontsize=11, fontweight="bold", color="white")

    ax.axvline(x=6, color="#DC3545", linewidth=1, linestyle="--", alpha=0.6, label="Minimum (6)")
    ax.axvline(x=8, color="#28A745", linewidth=1, linestyle="--", alpha=0.5, label="Target (8)")
    ax.set_xlim(0, 10)
    ax.set_xlabel("Score (out of 10)", fontsize=10, color="#555")
    ax.set_title("university — Azure Well-Architected Framework Pillar Scores",
                 fontsize=13, fontweight="bold", color="#1A1A2E", pad=14)
    ax.tick_params(axis="y", labelsize=10, colors="#333")
    ax.tick_params(axis="x", labelsize=9, colors="#666")
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color("#DDD")
    ax.xaxis.set_major_locator(plt.MultipleLocator(1))
    ax.grid(axis="x", color="#E0E0E0", linewidth=0.8, alpha=0.7)
    ax.legend(fontsize=9, loc="lower right", framealpha=0.9, edgecolor="#CCC")

    plt.tight_layout(pad=1.4)
    save_figure(fig, Path(__file__).with_suffix(".png"), dpi=150, bbox_inches="tight",
                facecolor=fig.get_facecolor())
    plt.close(fig)


if __name__ == "__main__":
    main()

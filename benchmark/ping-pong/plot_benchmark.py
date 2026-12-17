#!/usr/bin/env python3
"""
Plot streaming BQC benchmark results: success probability, qmem efficiency, and
compilation time vs n.

Usage:
    python plot_benchmark.py N=results/folder N=results/folder ...

    e.g.:
    python plot_benchmark.py \\
        1=results/bqc-streaming-n1_ti_rdam3-leiden3 \\
        2=results/bqc-streaming-n2_ti_rdam3-leiden3 \\
        3=results/bqc-streaming-n3_ti_rdam3-leiden3

Options:
    -o / --output       Output directory for plots (default: current directory)
    --format            Output format: pdf, png, svg (default: pdf)
    --name              Base filename stem for the success probability plot
                        (default: success_probability)
    --compilation-only  Only produce compilation time charts; skip success probability plot
"""

import argparse
import json
import os
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import pandas as pd

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "axes.spines.top": False,
        "axes.spines.right": False,
    }
)

_LINE_COLORS = {
    "optimized": "#2196F3",
    "unoptimized": "#FF9800",
}


# Ordered compilation stages shown in the bar chart.
# Each entry: (internal_key, display_label, bar_color)
_STAGE_ORDER = [
    ("python", "Python → HIR", "#4FC3F7"),
    ("step1_hir_to_mir", "HIR → MIR", "#81C784"),
    ("step2_mir_to_lir", "MIR → LIR", "#FFB74D"),
    ("step4_opt", "Reorder blocks", "#F06292"),
    ("translation", "Translation", "#CE93D8"),
]
_STAGE_KEYS = {key for key, _, _ in _STAGE_ORDER}

_DOMINANT_KEY = "step4_opt"
_SMALL_STAGES = [(k, l, c) for k, l, c in _STAGE_ORDER if k != _DOMINANT_KEY]
_, _DOMINANT_LABEL, _DOMINANT_COLOR = next(
    (k, l, c) for k, l, c in _STAGE_ORDER if k == _DOMINANT_KEY
)
_SRC_COLORS = ["#1565C0", "#E65100", "#2E7D32", "#6A1B9A"]

# Colours used in the reorder-blocks chart to highlight parity structure
_COLOR_SERVER = "#66BB6A"  # green  – server (all n)
_COLOR_CLIENT_ODD = "#42A5F5"  # blue   – client, odd n
_COLOR_CLIENT_EVEN = "#FFA726"  # orange – client, even n


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------


def load_summary(folder: str) -> pd.DataFrame:
    path = Path(folder) / "analysis" / "summary.csv"
    if not path.exists():
        raise FileNotFoundError(path)
    return pd.read_csv(path)


def load_manifest(folder: str) -> dict | None:
    path = (
        Path(folder)
        / "artifacts"
        / "compilator"
        / "compilator"
        / "compilator_manifest.json"
    )
    if not path.exists():
        return None
    with open(path) as f:
        manifest = json.load(f)
    # The manifest records absolute paths from where the dataset was first
    # compiled. Re-root them inside ``folder`` so a moved or copied dataset
    # reads its own analysis outputs, not files at the old location.
    marker = "artifacts/compilator/"
    for var in manifest.get("variants", []):
        for src in var.get("sources", []):
            for stage in src.get("stages", []):
                opath = stage.get("output_path", "")
                idx = opath.find(marker)
                if idx >= 0:
                    stage["output_path"] = str(Path(folder) / opath[idx:])
    return manifest


def _parse_analysis_value(path: str, tag: str) -> float | None:
    try:
        with open(path) as f:
            for line in f:
                stripped = line.strip()
                if stripped.startswith(f"[{tag}]"):
                    _, _, rest = stripped.partition(":")
                    return float(rest.strip())
    except (FileNotFoundError, ValueError, OSError):
        pass
    return None


def _pass_outputs_from_manifest(manifest: dict) -> dict[str, dict[str, str]]:
    """Return {src_name: {pass_name: output_path}} for the primary variant."""
    variants = manifest.get("variants", [])
    target = next(
        (
            v
            for v in variants
            if v.get("name", "").lower() not in ("optimized", "unoptimized")
        ),
        variants[0] if variants else None,
    )
    if target is None:
        return {}
    result: dict[str, dict[str, str]] = {}
    for src in target.get("sources", []):
        src_name = src["name"]
        result[src_name] = {}
        for stage in src.get("stages", []):
            if stage.get("stage") == "optimizer":
                pname = stage.get("pass", "")
                opath = stage.get("output_path", "")
                if pname and opath:
                    result[src_name][pname] = opath
    return result


def load_analysis_from_manifest(manifest: dict) -> dict:
    """
    Extract ESP product and QMem efficiency from manifest pass outputs.

    Returns::

        {
          'esp':  {'unopt': float|None, 'opt': float|None},
          'qmem': {
              'client': {'unopt': float|None, 'opt': float|None},
              'server': {'unopt': float|None, 'opt': float|None},
          }
        }

    ESP is the product across all sources (client × server).
    """
    import numpy as np

    pass_outputs = _pass_outputs_from_manifest(manifest)

    # Per-source ESP and product
    esp_sources: dict[str, dict[str, float | None]] = {}
    esp: dict[str, float | None] = {}
    for suffix, pname in [("unopt", "step_esp_unopt"), ("opt", "step_esp_opt")]:
        vals = []
        for src_name, passes in pass_outputs.items():
            if src_name not in esp_sources:
                esp_sources[src_name] = {}
            if pname in passes:
                v = _parse_analysis_value(passes[pname], "ESP")
                esp_sources[src_name][suffix] = v
                if v is not None:
                    vals.append(v)
            else:
                esp_sources[src_name].setdefault(suffix, None)
        esp[suffix] = float(np.prod(vals)) if vals else None

    # QMem per source
    qmem: dict[str, dict[str, float | None]] = {}
    for src_name, passes in pass_outputs.items():
        qmem[src_name] = {}
        for suffix, pname in [("unopt", "step_qmem_unopt"), ("opt", "step_qmem_opt")]:
            v = (
                _parse_analysis_value(passes[pname], "QMem Efficiency")
                if pname in passes
                else None
            )
            qmem[src_name][suffix] = v

    return {"esp": esp, "esp_sources": esp_sources, "qmem": qmem}


# ---------------------------------------------------------------------------
# Plots
# ---------------------------------------------------------------------------


def plot_success(
    ax: plt.Axes,
    ns: list[int],
    summaries: dict[int, pd.DataFrame],
    manifests: dict[int, dict] | None = None,
) -> None:
    """Line graph: success probability + ESP product (dashed) vs n.

    Colour code: blue = optimized, orange = unoptimized.
    Solid = simulation, dashed = ESP product (client × server).
    """
    import numpy as np

    opt_vals, unopt_vals = [], []
    for n in ns:
        df = summaries[n]
        opt_row = df[df["task"] == "optimized"]
        unopt_row = df[df["task"] == "unoptimized"]
        opt_vals.append(
            float(opt_row["success_percentage"].iloc[0])
            if not opt_row.empty
            else float("nan")
        )
        unopt_vals.append(
            float(unopt_row["success_percentage"].iloc[0])
            if not unopt_row.empty
            else float("nan")
        )

    ax.plot(
        ns,
        opt_vals,
        marker="o",
        linewidth=2,
        markersize=7,
        color=_LINE_COLORS["optimized"],
        label="Sim. optimized",
    )
    ax.plot(
        ns,
        unopt_vals,
        marker="s",
        linewidth=2,
        markersize=7,
        color=_LINE_COLORS["unoptimized"],
        label="Sim. unoptimized",
    )

    # ESP product overlay (dashed, same colour per variant)
    if manifests:
        esp_opt, esp_unopt = [], []
        for n in ns:
            if n in manifests:
                analysis = load_analysis_from_manifest(manifests[n])
                esp = analysis.get("esp", {})
                v_opt = esp.get("opt")
                v_unopt = esp.get("unopt")
                esp_opt.append(v_opt * 100.0 if v_opt is not None else float("nan"))
                esp_unopt.append(
                    v_unopt * 100.0 if v_unopt is not None else float("nan")
                )
            else:
                esp_opt.append(float("nan"))
                esp_unopt.append(float("nan"))

        if any(not np.isnan(v) for v in esp_opt):
            ax.plot(
                ns,
                esp_opt,
                linewidth=2,
                linestyle="--",
                color=_LINE_COLORS["optimized"],
                label="ESP optimized",
            )
        if any(not np.isnan(v) for v in esp_unopt):
            ax.plot(
                ns,
                esp_unopt,
                linewidth=2,
                linestyle="--",
                color=_LINE_COLORS["unoptimized"],
                label="ESP unoptimized",
            )

    ax.set_xlabel("n", fontsize=14)
    ax.set_ylabel("Success probability (%)", fontsize=14)
    ax.set_xticks(ns)
    ax.set_ylim(0, 105)
    ax.yaxis.set_minor_locator(ticker.MultipleLocator(5))
    ax.grid(True, which="major", alpha=0.25)
    ax.legend(fontsize=15)


def plot_qmem(
    ax: plt.Axes,
    ns: list[int],
    manifests: dict[int, dict],
    src: str,
) -> None:
    """Line graph: qubit memory efficiency for one node (client or server).

    Blue = optimized, orange = unoptimized.
    """
    data: dict[str, list[float]] = {"unopt": [], "opt": []}

    for n in ns:
        qmem = (
            load_analysis_from_manifest(manifests[n]).get("qmem", {})
            if n in manifests
            else {}
        )
        for suffix in ("unopt", "opt"):
            v = qmem.get(src, {}).get(suffix)
            data[suffix].append(v * 100.0 if v is not None else float("nan"))

    for suffix, label, marker in [
        ("opt", "Optimized", "o"),
        ("unopt", "Unoptimized", "s"),
    ]:
        ax.plot(
            ns,
            data[suffix],
            marker=marker,
            linewidth=2,
            markersize=6,
            color=_LINE_COLORS["optimized" if suffix == "opt" else "unoptimized"],
            label=label,
        )

    ax.set_xlabel("n", fontsize=14)
    ax.set_ylabel("Memory efficiency (%)", fontsize=14)
    ax.set_xticks(ns)
    ax.set_ylim(-5, 105)
    ax.yaxis.set_minor_locator(ticker.MultipleLocator(10))
    ax.grid(True, which="major", alpha=0.25)
    ax.legend(fontsize=15)


def plot_esp_sources(
    ax: plt.Axes,
    ns: list[int],
    manifests: dict[int, dict],
) -> None:
    """Line graph: per-source ESP (client and server, optimized vs unoptimized).

    Colour code: blue = optimized, orange = unoptimized.
    Line style: solid + circle = client, dashed + square = server.
    """
    import numpy as np

    data: dict[str, dict[str, list[float]]] = {
        "client": {"unopt": [], "opt": []},
        "server": {"unopt": [], "opt": []},
    }

    for n in ns:
        if n in manifests:
            esp_src = load_analysis_from_manifest(manifests[n]).get("esp_sources", {})
            for src in ("client", "server"):
                for suffix in ("opt", "unopt"):
                    v = esp_src.get(src, {}).get(suffix)
                    data[src][suffix].append(
                        v * 100.0 if v is not None else float("nan")
                    )
        else:
            for src in ("client", "server"):
                for suffix in ("opt", "unopt"):
                    data[src][suffix].append(float("nan"))

    style = {"client": ("-", "o"), "server": ("--", "s")}
    for src in ("client", "server"):
        ls, mk = style[src]
        for suffix in ("opt", "unopt"):
            vals = data[src][suffix]
            if any(not np.isnan(v) for v in vals):
                color = _LINE_COLORS["optimized" if suffix == "opt" else "unoptimized"]
                ax.plot(
                    ns,
                    vals,
                    marker=mk,
                    linewidth=2,
                    markersize=6,
                    linestyle=ls,
                    color=color,
                    label=f"{src.capitalize()} {suffix}",
                )

    ax.set_xlabel("n", fontsize=14)
    ax.set_ylabel("ESP (%)", fontsize=14)
    ax.set_xticks(ns)
    ax.set_ylim(-5, 105)
    ax.yaxis.set_minor_locator(ticker.MultipleLocator(10))
    ax.grid(True, which="major", alpha=0.25)
    ax.legend(fontsize=15)


def _stage_key(stage: dict) -> str | None:
    """Map a manifest stage entry to an internal stage key, or None to skip."""
    s = stage["stage"]
    if s == "python":
        return "python"
    if s == "optimizer":
        return stage.get("pass")
    if s == "translator":
        if stage.get("program_variant") == "optimized":
            return "translation"
        return None
    return None


def compile_times_by_stage(manifest: dict) -> dict[str, dict[str, float]]:
    """Return {source_name: {stage_key: mean_seconds}} for the optimized pipeline."""
    variants = manifest["variants"]
    target = next(
        (v for v in variants if "optimized" in v.get("name", "").lower()),
        variants[0],
    )
    result: dict[str, dict[str, float]] = {}
    for source in target["sources"]:
        name: str = source["name"]
        result[name] = {}
        for stage in source["stages"]:
            key = _stage_key(stage)
            if key is None:
                continue
            result[name][key] = result[name].get(key, 0.0) + stage["stats"]["mean_s"]
    return result


def _make_compilation_figure(
    ns: list[int],
    all_data: dict[int, dict[str, dict[str, float]]],
    all_sources: list[str],
    stage_list: list[tuple[str, str, str]],
) -> plt.Figure:
    """Shared helper: one figure with one axes, bars grouped by n, stacked by stage."""
    from matplotlib.patches import Patch

    n_groups = len(ns)
    bar_w = 0.25
    gap = 0.04
    half_span = (len(all_sources) * bar_w + (len(all_sources) - 1) * gap) / 2
    src_offset = {
        src: -half_span + i * (bar_w + gap) + bar_w / 2
        for i, src in enumerate(all_sources)
    }
    x_base = np.arange(n_groups)
    src_color = {
        src: _SRC_COLORS[i % len(_SRC_COLORS)] for i, src in enumerate(all_sources)
    }

    fig, ax = plt.subplots(figsize=(9, 5))

    for src in all_sources:
        x_pos = x_base + src_offset[src]
        bottoms = np.zeros(n_groups)
        for sk, sl, sc in stage_list:
            heights = np.array(
                [all_data[ns[i]].get(src, {}).get(sk, 0.0) for i in range(n_groups)]
            )
            ax.bar(
                x_pos,
                heights,
                bar_w,
                bottom=bottoms,
                color=sc,
                edgecolor="white",
                linewidth=0.4,
                zorder=3,
            )
            bottoms += heights
        ax.text(
            x_base[-1] + src_offset[src],
            bottoms[-1] * 1.02,
            src,
            ha="center",
            va="bottom",
            fontsize=10,
            color=src_color[src],
        )

    ax.set_xticks(x_base, [str(n) for n in ns], fontsize=12)
    ax.set_xlabel("n  (number of qubits)", fontsize=12)
    ax.set_ylabel("Mean time (s)", fontsize=12)
    ax.grid(True, axis="y", alpha=0.22, zorder=0)
    ax.legend(
        handles=[Patch(facecolor=c, label=l) for _, l, c in stage_list],
        fontsize=11,
        loc="upper left",
        framealpha=0.85,
        edgecolor="#ccc",
    )
    fig.tight_layout()
    return fig


def plot_compilation_reorder(
    ns: list[int],
    manifests: dict[int, dict],
) -> plt.Figure:
    """Bar chart of the 'Reorder blocks' stage."""
    from matplotlib.patches import Patch

    all_data = {n: compile_times_by_stage(manifests[n]) for n in ns}
    all_sources = sorted({src for d in all_data.values() for src in d})
    n_groups = len(ns)
    bar_w = 0.25
    gap = 0.04
    half_span = (len(all_sources) * bar_w + (len(all_sources) - 1) * gap) / 2
    src_offset = {
        src: -half_span + i * (bar_w + gap) + bar_w / 2
        for i, src in enumerate(all_sources)
    }
    x_base = np.arange(n_groups)

    fig, ax = plt.subplots(figsize=(9, 5))

    for src in all_sources:
        color = _COLOR_SERVER if src == "server" else _COLOR_CLIENT_ODD
        x_pos = x_base + src_offset[src]
        heights = np.array(
            [all_data[n].get(src, {}).get(_DOMINANT_KEY, 0.0) for n in ns]
        )
        ax.bar(
            x_pos,
            heights,
            bar_w,
            color=color,
            edgecolor="white",
            linewidth=0.4,
            zorder=3,
        )
        ax.text(
            x_base[-1] + src_offset[src],
            heights[-1] * 1.02,
            src,
            ha="center",
            va="bottom",
            fontsize=10,
        )

    ax.set_xticks(x_base, [str(n) for n in ns], fontsize=12)
    ax.set_xlabel("n  (number of qubits)", fontsize=12)
    ax.set_ylabel("Mean time (s)", fontsize=12)
    ax.grid(True, axis="y", alpha=0.22, zorder=0)
    ax.legend(
        handles=[
            Patch(facecolor=_COLOR_SERVER, label="Server"),
            Patch(facecolor=_COLOR_CLIENT_ODD, label="Client"),
        ],
        fontsize=11,
        loc="upper left",
        framealpha=0.85,
        edgecolor="#ccc",
    )
    fig.tight_layout()
    return fig


def plot_compilation_other(
    ns: list[int],
    manifests: dict[int, dict],
) -> plt.Figure:
    """Bar chart of all compilation stages except 'Reorder blocks'."""
    all_data = {n: compile_times_by_stage(manifests[n]) for n in ns}
    all_sources = sorted({src for d in all_data.values() for src in d})
    return _make_compilation_figure(ns, all_data, all_sources, _SMALL_STAGES)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "datasets",
        nargs="+",
        metavar="N=FOLDER",
        help="Mapping of integer n to dataset folder, e.g. 1=results/bqc-streaming-n1",
    )
    parser.add_argument(
        "-o",
        "--output",
        default=".",
        metavar="DIR",
        help="Output directory for plot files (default: current directory)",
    )
    parser.add_argument(
        "--format",
        default="pdf",
        choices=["pdf", "png", "svg"],
        help="Output file format (default: pdf)",
    )
    parser.add_argument(
        "--name",
        default="success_probability",
        metavar="STEM",
        help="Base filename stem for the success probability plot",
    )
    parser.add_argument(
        "--compilation-only",
        action="store_true",
        default=False,
        help="Only produce compilation time charts; skip success probability plot",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    mapping: dict[int, str] = {}
    for entry in args.datasets:
        if "=" not in entry:
            print(f"Error: expected N=FOLDER, got: {entry!r}", file=sys.stderr)
            return 1
        n_str, folder = entry.split("=", 1)
        try:
            n = int(n_str)
        except ValueError:
            print(f"Error: n must be an integer, got: {n_str!r}", file=sys.stderr)
            return 1
        mapping[n] = folder

    ns = sorted(mapping)
    summaries: dict[int, pd.DataFrame] = {}
    manifests: dict[int, dict] = {}
    skipped: list[int] = []

    for n in ns:
        if not args.compilation_only:
            try:
                summaries[n] = load_summary(mapping[n])
            except FileNotFoundError as exc:
                print(f"Warning: missing {exc}, skipping n={n}", file=sys.stderr)
                skipped.append(n)
                continue

        manifest = load_manifest(mapping[n])
        if manifest is None:
            print(
                f"Warning: manifest not found for n={n}, compilation plots will be skipped",
                file=sys.stderr,
            )
        else:
            manifests[n] = manifest

    ns = [n for n in ns if n not in skipped]
    if not ns:
        print("Error: no valid datasets found.", file=sys.stderr)
        return 1

    os.makedirs(args.output, exist_ok=True)

    # Plot 1: success probability + ESP product overlay (skipped in compilation-only mode)
    if not args.compilation_only:
        fig, ax = plt.subplots(figsize=(8, 5))
        plot_success(ax, ns, summaries, manifests=manifests if manifests else None)
        fig.tight_layout()
        out = os.path.join(args.output, f"{args.name}.{args.format}")
        fig.savefig(out, dpi=150)
        print(f"Saved: {out}")
        plt.close(fig)

        # Plots 2 & 3: qmem efficiency — one file per node
        if manifests:
            ns_m = [n for n in ns if n in manifests]

            for src in ("client", "server"):
                fig, ax = plt.subplots(figsize=(8, 5))
                plot_qmem(ax, ns_m, manifests, src=src)
                ax.set_title(
                    f"Qubit memory efficiency — {src.capitalize()}", fontsize=15
                )
                fig.tight_layout()
                out = os.path.join(args.output, f"qmem_efficiency_{src}.{args.format}")
                fig.savefig(out, dpi=150)
                print(f"Saved: {out}")
                plt.close(fig)

            # Plot 4: per-source ESP (client and server, without multiplying)
            fig, ax = plt.subplots(figsize=(8, 5))
            plot_esp_sources(ax, ns_m, manifests)
            ax.set_title("ESP per source", fontsize=15)
            fig.tight_layout()
            out = os.path.join(args.output, f"esp_sources.{args.format}")
            fig.savefig(out, dpi=150)
            print(f"Saved: {out}")
            plt.close(fig)
        else:
            print("No manifests found; skipping qmem/esp plots.", file=sys.stderr)

    # Plots 5a/5b: compilation time (two separate files)
    ns_comp = [n for n in ns if n in manifests]
    if ns_comp:
        fig_r = plot_compilation_reorder(ns_comp, manifests)
        out_r = os.path.join(args.output, f"compilation_time_reorder.{args.format}")
        fig_r.savefig(out_r, dpi=150)
        print(f"Saved: {out_r}")
        plt.close(fig_r)

        fig_o = plot_compilation_other(ns_comp, manifests)
        out_o = os.path.join(args.output, f"compilation_time_other.{args.format}")
        fig_o.savefig(out_o, dpi=150)
        print(f"Saved: {out_o}")
        plt.close(fig_o)
    else:
        print(
            "No compilator manifests found; skipping compilation time plots.",
            file=sys.stderr,
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

from qoala.util.runner import AppResult
from qoala_bench.analyzers.base import AnalyzeResult, DataAnalyzer
from qoala_bench.registry import register_analyzer
from qoala_bench.utils import load_all_results_from_directory


@register_analyzer("ghz_correlation")
class GhzCorrelationAnalyzer(DataAnalyzer):
    """
    GHZ-style correlation analyzer.

    Each node's program returns a single measurement value.  A run is a
    "success" iff every node's measurement is identical (i.e. all 0 or all 1),
    which is the protocol-correct signature of a GHZ state measured in Z.

    Config params:
      - nodes: optional list[str] of node names to check.  If omitted, uses
        every node found in the first AppResult.
      - require_value: optional int (0 or 1).  If set, the run only counts as
        a success when all nodes agree AND the shared value equals this.
      - mode: "all_equal" (default) — success iff every node returned the
        same outcome (Z-basis GHZ signature). "parity_zero" — success iff
        the XOR of every node's outcome is 0 (X-basis GHZ signature,
        i.e. the (|+..+> + |-..->)/sqrt(2) state).
        The other metric is also reported in the summary for cross-check.
    """

    def analyze(
        self, dataset_dirs: List[str], params: Dict[str, Any]
    ) -> AnalyzeResult:
        node_filter: Optional[List[str]] = params.get("nodes")
        require_value: Optional[int] = params.get("require_value")
        mode: str = params.get("mode", "all_equal")
        if mode not in ("all_equal", "parity_zero"):
            raise ValueError(
                f"Unknown ghz_correlation mode '{mode}'. "
                "Expected 'all_equal' or 'parity_zero'."
            )

        all_summaries: List[Dict[str, Any]] = []

        for dataset_dir in dataset_dirs:
            raw_dir = Path(dataset_dir) / "raw"

            for task_dir in sorted(raw_dir.iterdir()):
                if not task_dir.is_dir():
                    continue

                label = task_dir.name
                app_results = load_all_results_from_directory(str(task_dir))

                rows = self._extract_rows(
                    app_results, node_filter=node_filter
                )
                summary = self._summarize(rows, require_value, mode)
                summary["task"] = label
                summary["dataset"] = Path(dataset_dir).name

                self._write_csv(
                    Path(dataset_dir) / "analysis" / f"{label}_results.csv",
                    rows,
                    summary["nodes"],
                )
                all_summaries.append(summary)

                joined = ",".join(summary["nodes"])
                print(
                    f"[{label}] mode={summary['mode']} "
                    f"all_equal={summary['all_equal_percentage']:.2f}% "
                    f"parity_zero={summary['parity_zero_percentage']:.2f}% "
                    f"(n={summary['iterations']}), "
                    f"nodes=[{joined}], "
                    f"mean_duration={summary['mean_duration']:.2f}"
                )

        if len(all_summaries) > 1:
            self._write_summary_csv(
                Path(dataset_dirs[0]) / "analysis" / "summary.csv",
                all_summaries,
            )

        return AnalyzeResult(outputs={"summaries": all_summaries})

    def _extract_rows(
        self,
        app_results: List[AppResult],
        *,
        node_filter: Optional[List[str]],
    ) -> List[Dict[str, Any]]:
        rows: List[Dict[str, Any]] = []

        for app_result in app_results:
            br = app_result.batch_results
            node_names = node_filter if node_filter else list(br.keys())

            if not node_names:
                continue

            n_iters = len(br[node_names[0]].results)
            for i in range(n_iters):
                outcomes: Dict[str, int] = {}
                missing = False
                for name in node_names:
                    values = br[name].results[i].values
                    if not values:
                        missing = True
                        break
                    outcomes[name] = next(iter(values.values()))

                start, end = br[node_names[0]].timestamps[i]
                duration = end - start

                rows.append(
                    {
                        "outcomes": outcomes,
                        "missing": missing,
                        "duration": duration,
                    }
                )
        return rows

    def _summarize(
        self,
        rows: List[Dict[str, Any]],
        require_value: Optional[int],
        mode: str = "all_equal",
    ) -> Dict[str, Any]:
        if not rows:
            return {
                "iterations": 0,
                "mode": mode,
                "all_equal_count": 0,
                "all_equal_percentage": 0.0,
                "parity_zero_count": 0,
                "parity_zero_percentage": 0.0,
                "correlated": 0,
                "correlation_percentage": 0.0,
                # Alias for compatibility with the BQC/rotation plot scripts.
                "success_count": 0,
                "success_percentage": 0.0,
                "missing": 0,
                "mean_duration": 0.0,
                "std_duration": 0.0,
                "min_duration": 0.0,
                "max_duration": 0.0,
                "nodes": [],
                "distribution": {},
            }

        node_names = list(rows[0]["outcomes"].keys())
        missing = sum(1 for r in rows if r["missing"])
        usable = [r for r in rows if not r["missing"]]

        all_equal_count = 0
        parity_zero_count = 0
        distribution: Dict[str, int] = {}
        for r in usable:
            vals = list(r["outcomes"].values())
            key = ",".join(str(v) for v in vals)
            distribution[key] = distribution.get(key, 0) + 1

            all_eq = all(v == vals[0] for v in vals)
            parity = 0
            for v in vals:
                parity ^= int(v) & 1

            if all_eq and (require_value is None or vals[0] == require_value):
                all_equal_count += 1
            if parity == 0:
                parity_zero_count += 1

        n = len(rows)
        all_equal_pct = 100.0 * all_equal_count / n if n else 0.0
        parity_zero_pct = 100.0 * parity_zero_count / n if n else 0.0
        if mode == "parity_zero":
            primary_count = parity_zero_count
            primary_pct = parity_zero_pct
        else:
            primary_count = all_equal_count
            primary_pct = all_equal_pct

        durations = np.array([r["duration"] for r in usable], dtype=float)
        return {
            "iterations": n,
            "mode": mode,
            "all_equal_count": all_equal_count,
            "all_equal_percentage": all_equal_pct,
            "parity_zero_count": parity_zero_count,
            "parity_zero_percentage": parity_zero_pct,
            # "correlated" / "correlation_percentage" follow the selected mode
            # so existing call sites and CSVs keep their semantics.
            "correlated": primary_count,
            "correlation_percentage": primary_pct,
            # Aliases so the BQC/rotation plot scripts can read summary.csv
            # without a GHZ-specific column name.
            "success_count": primary_count,
            "success_percentage": primary_pct,
            "missing": missing,
            "mean_duration": float(durations.mean()) if usable else 0.0,
            "std_duration": float(durations.std()) if usable else 0.0,
            "min_duration": float(durations.min()) if usable else 0.0,
            "max_duration": float(durations.max()) if usable else 0.0,
            "nodes": node_names,
            "distribution": distribution,
        }

    def _write_csv(
        self,
        path: Path,
        rows: List[Dict[str, Any]],
        node_names: List[str],
    ) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["correlated", "duration", *node_names])
            for r in rows:
                if r["missing"]:
                    writer.writerow(
                        ["", r["duration"], *["" for _ in node_names]]
                    )
                    continue
                vals = [r["outcomes"].get(n, "") for n in node_names]
                all_eq = all(v == vals[0] for v in vals)
                writer.writerow([int(all_eq), r["duration"], *vals])

    def _write_summary_csv(
        self, path: Path, rows: List[Dict[str, Any]]
    ) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        flat: List[Dict[str, Any]] = []
        for r in rows:
            r2 = dict(r)
            r2["nodes"] = "|".join(r["nodes"])
            r2["distribution"] = ";".join(
                f"{k}={v}" for k, v in r["distribution"].items()
            )
            flat.append(r2)
        keys = flat[0].keys()
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=keys)
            writer.writeheader()
            writer.writerows(flat)

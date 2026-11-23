"""Render benchmarks.json as Markdown tables (median [min-max] seconds, peak RSS, sizes)."""

from __future__ import annotations

import json
import sys
from pathlib import Path


def fmt(stage: dict) -> str:
    return f"{stage['median_s']:.4g} [{stage['min_s']:.4g}-{stage['max_s']:.4g}]"


def main(path: Path) -> None:
    r = json.loads(path.read_text())
    m = r["machine"]
    print(f"Machine: {m['cpu']}, {m['logical_cpus']} logical CPUs, {m['memory']} RAM; {m['os']}")
    print(
        f"Python {m['python']}, NumPy {m['numpy']}, Matplotlib {m['matplotlib']}, Pillow {m['pillow']}, "
        f"phasepulse {m['phasepulse']}, {m['rustc']} ({m['rust_build']}); {m['ffmpeg']}"
    )
    print(f"Seeds: {r['seeds']}\n")
    print(
        "| dataset | mode | stage | median s [min-max], 1 warm-up + 3 runs | peak RSS MiB (worker VmHWM / ffmpeg upper bound) | sizes |"
    )
    print("|---|---|---|---|---|---|")
    for name, case in r["cases"].items():
        if name == "huge_native":
            continue
        for mode in ("ingest", "static", "animate"):
            v = case.get(mode, {})
            if "error" in v:
                print(f"| {name} | {mode} | ERROR | {v['error'][-120:]} | | |")
                continue
            sizes = {k: v[k] for k in v if k.endswith("bytes")}
            if mode == "ingest":
                sizes.update(case["inputs"])
            first = True
            for stage, s in v.get("stages", {}).items():
                rss = (
                    f"{v['peak_rss_MiB_self']:.1f} / ≤{v['peak_rss_MiB_children_upper_bound']:.1f}"
                    if first
                    else ""
                )
                size = ", ".join(f"{k}={val:,}" for k, val in sizes.items()) if first else ""
                print(f"| {name} | {mode} | {stage} | {fmt(s)} | {rss} | {size} |")
                first = False
            for extra in ("svg_skipped", "frames", "fps_rendered_median"):
                if extra in v:
                    print(f"| {name} | {mode} | {extra} | {v[extra]} | | |")
    h = r["cases"].get("huge_native")
    if h:
        if "error" in h:
            print(f"\nhuge_native: ERROR {h['error'][-300:]}")
            return
        print(f"\nhuge_native ({h['n_scalars']:,} scalars in memory): {h.get('note', '')}")
        print("\n| stage | median s [min-max] |\n|---|---|")
        for stage, s in h.get("stages", {}).items():
            print(f"| {stage} | {fmt(s)} |")
        print(f"\npeak RSS: {h.get('peak_rss_MiB_self', 0):.1f} MiB")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "docs/reports/round-05/benchmarks.json"))

# API, CLI and visual conventions: PhasePulse vs. MatriPulse and TopoPulse

**Status:** comparison done 2026-11-22 (the last item of `PROMPTS/02`); the proposals at the end
**await a user decision**. Siblings were read without being modified, at the commits recorded in
`brand-audit.md` (MatriPulse `609073e`, TopoPulse `4aef637`). Paths are relative to each sibling repo.

## Python API

| Aspect | MatriPulse | TopoPulse | PhasePulse | Assessment |
|---|---|---|---|---|
| Animate entry point | `animate_heatmap(data, output, *, row_labels, column_labels, time_labels, config, **overrides) -> None` (`src/matripulse/api.py:13-22`) | `animate_network(network, *, node_data, output, edge_data, config, events, ...) -> AnimationResult` (`src/topopulse/api.py:287-298`) | `animate_phase(data, *, output, axes, fps, duration, n_frames, trail, ...) -> AnimationResult` | Verb-noun naming matches both. `output` is keyword-only, as in TopoPulse (MatriPulse takes it positionally). |
| Static entry point | none | `plot_network(network, *, ..., output)` (`api.py:273`) | `plot_phase(data, *, output, axes, ...)` | Matches TopoPulse. |
| Result object | `None` | `AnimationResult` with `output_path`, `metadata_path`, `to_dict()` (`src/topopulse/results.py:24-28`) | `AnimationResult` / `PlotResult` with `output`, `metadata_path`, `metadata` | **Differs**: field `output` vs. `output_path`; no `to_dict()`. |
| Options | pydantic config sections + `**overrides`; TOML/YAML files (`config.py`) | pydantic `NetworkConfig`/`AnimationConfig` + files | plain keyword arguments, no config objects or files | **Differs** from both. Fewer options so far; keywords keep the API small. |
| Default fps | 10 (`config.py:98`) | 12 (`config.py:84`) | 20 | **All three differ.** |
| Default dpi | 120 (`config.py:67`), figsize 8×6 | 120 (`config.py:89`), resolution 1280×720 | static 120 (6×5 in); **animation 100** | Static matches; animation default **differs**. |
| Video formats | GIF, MP4, WebM (`api.py:27`) | GIF, MP4, WebM (`src/topopulse/animation.py:132`) | GIF, MP4 | WebM missing. |
| Missing-ffmpeg error | `EncoderNotFoundError` (`errors.py`) | `RenderingError("FFmpeg is required ...")` (`animation.py:134-135`) | `EncoderNotFoundError`, raised before rendering | Name matches MatriPulse. |
| Time → frames | one frame per matrix time slice | one frame per data time point; `time_mode` `uniform`/`proportional`/`custom` (`config.py:91`) | frames evenly spaced in **physical time** over the shared range | Different by design: trajectories are irregular and ragged. The siblings repeat frames to show time proportionally; PhasePulse samples physical time directly. |
| Metadata sidecar | `<file>.<ext>.metadata.json` | `path.with_suffix(".metadata.json")` (`animation.py:155`) | `<file>.<ext>.metadata.json` | Follows MatriPulse (unambiguous when several formats share a stem). |
| Metadata `version` | from the native module | hard-coded `"0.1.0"` (`animation.py`) | from installed package metadata | — |

## CLI

| Aspect | MatriPulse | TopoPulse | PhasePulse | Assessment |
|---|---|---|---|---|
| Framework | argparse (`src/matripulse/cli.py:26`) | typer (`src/topopulse/cli.py:14`) | argparse | Matches MatriPulse; no extra dependency. |
| Animate syntax | `matripulse animate data.npy --output heatmap.mp4 --fps 10` | `topopulse animate network.csv activity.csv --output signaling.mp4` | `phasepulse animate data.csv --x x --y y -o out.gif --fps 20` | Same shape: subcommand, positional input, `--output/-o`, `--fps`. |
| Subcommands | `animate`, `validate`, `inspect`, `benchmark`, `info` | `animate`, `plot`, `validate`, `inspect` (+ datasets) | `plot`, `animate`, `validate` | `inspect`/`info` missing. |
| `--version` | yes | not seen in `cli.py` | yes | — |
| Verbosity | `-v/--verbose`, `--quiet` (`cli.py:31-32`) | none | none | Missing in PhasePulse. |
| Config file | `--config` | `--config` | none | Missing (see API). |
| JSON output | `validate/inspect --json` | `animate`/`validate`/`inspect` print JSON | `validate` prints JSON; `plot`/`animate` print the output paths | Partly aligned. |
| Errors | `MatriPulseError`, `OSError`, `ValueError` → message, exit 2 (`cli.py:241-243`) | no handler in `cli.py` (traceback; Click/typer default exit code) | `PhasePulseError` (incl. `InputError`, which subclasses `ValueError`) → one-line message, exit 2; anything else → traceback | Close to MatriPulse, but `OSError` (e.g. permission denied on the output) still produces a traceback in PhasePulse. |
| `--no-metadata` | yes | config field `emit_metadata` | yes | Matches MatriPulse. |

## Visual conventions

The siblings draw heatmaps and networks, so they share no trajectory-specific conventions. Points
of contact:

- **Fonts:** all three use Matplotlib defaults. PhasePulse records the resolved font (DejaVu Sans,
  10 pt); MatriPulse configures 10 pt (`config.py:68`).
- **Time label:** both siblings put it in the **axes title**. MatriPulse uses
  `"{title} — {time_label}"` (`src/matripulse/render.py:121`); TopoPulse uses
  `title=f"Time: {display_label}"` (`src/topopulse/animation.py:101`). TopoPulse's bottom-left text
  (`rendering.py:197`) is for perturbation *event* labels, not time. PhasePulse uses a bottom-left
  figure label `t = 3.5 s`, kept out of the layout. **Differs from both.** PhasePulse freezes the
  layout after the first frame, so a title label would also keep the axes fixed: see proposal 5.
- **Colours:** both siblings use viridis/plasma colormaps for *values*; PhasePulse uses the
  Okabe–Ito categorical palette for trajectory identity (data palette, separate from the brand —
  user decision, `brand-audit.md` §4). No conflict.
- **Legend:** PhasePulse places it outside the axes (markers must not be read as data). The siblings
  have no comparable categorical legend.

## Proposals (need a user decision; nothing changed)

1. **Animation dpi default 100 → 120** to match both siblings and PhasePulse's static default.
   Cost: frames 1.44× larger (GIF memory per frame and file size grow accordingly).
2. **Treat `OSError` on output as exit 2** with a one-line message, like MatriPulse.
3. **Result objects**: add `output_path` (alias) and `to_dict()` for TopoPulse parity, or keep
   `output`. I'd add `to_dict()` only, so the CLI can print the same JSON TopoPulse prints.
4. **fps default**: leave at 20. The siblings disagree with each other (10 vs. 12), so there is no
   suite convention to adopt.
5. **Time label in the title** (`"{title} — t = 3.5 s"`, or `"t = 3.5 s"` without a title), matching
   both siblings' placement. The layout is frozen after the first frame, so the axes stay fixed;
   the first frame's label must then be the widest, or the label must be padded to a fixed width.
   I'd adopt this for suite consistency.
6. **Not proposed now:** WebM, config files, `inspect`/`info`, `-v/--quiet`. These are new features,
   to decide in the docs/release milestone.

# CLI reference

Generated from `phasepulse --help` for version `0.1.0.dev0`.

Exit codes: `0` success; `2` invalid input or usage, or an operating-system error reading input or writing output (one line on stderr). Anything else is a bug and prints a traceback.

## `phasepulse  --help`

```text
usage: phasepulse [-h] [--version] {plot,animate,validate} ...

Phase-space figures and animations from precomputed trajectories (never
integrates, interpolates or reorders data)

positional arguments:
  {plot,animate,validate}
    plot                render a 2D or 3D phase portrait (SVG, PNG or PDF)
    animate             animate trajectories growing in physical time (GIF, or
                        MP4 via ffmpeg)
    validate            validate input and print a JSON report

options:
  -h, --help            show this help message and exit
  --version             show program's version number and exit
```

## `phasepulse plot --help`

```text
usage: phasepulse plot [-h] [--time TIME] [--trajectory-id COLUMN]
                       [--states STATES] [--unit NAME=UNIT]
                       [--time-unit TIME_UNIT] [--x X] [--y Y] [--z Z]
                       [--elev ELEV] [--azim AZIM] --output OUTPUT
                       [--title TITLE] [--equal-aspect] [--no-markers]
                       [--width WIDTH] [--height HEIGHT] [--dpi DPI]
                       [--no-metadata] [--theme {light,dark}]
                       [--decimate {rdp}] [--tolerance-px TOLERANCE_PX]
                       input

positional arguments:
  input                 CSV/TSV file with a header row

options:
  -h, --help            show this help message and exit
  --time TIME           time column (default: time)
  --trajectory-id COLUMN
                        column identifying trajectories (default: whole file
                        is one trajectory)
  --states STATES       comma-separated state columns to read (default: all
                        other columns)
  --unit NAME=UNIT      unit label for a state, repeatable; never inferred
                        from headers
  --time-unit TIME_UNIT
                        unit label of the time column
  --x X                 state on the horizontal axis (default: x)
  --y Y                 state on the vertical axis (default: y)
  --z Z                 optional third state; renders a 3D portrait
  --elev ELEV           3D camera elevation, degrees
  --azim AZIM           3D camera azimuth, degrees
  --output OUTPUT, -o OUTPUT
                        .svg, .png or .pdf
  --title TITLE
  --equal-aspect        same scale on both axes
  --no-markers          omit start/end markers
  --width WIDTH         inches (default: 6.0)
  --height HEIGHT       inches (default: 5.0)
  --dpi DPI             (default: 120)
  --no-metadata         do not write <output>.metadata.json
  --theme {light,dark}  figure theme (default: light)
  --decimate {rdp}      opt-in: simplify the drawn path in display pixels (2D
                        only; default: every sample)
  --tolerance-px TOLERANCE_PX
                        largest drawn-path deviation with --decimate
```

## `phasepulse animate --help`

```text
usage: phasepulse animate [-h] [--time TIME] [--trajectory-id COLUMN]
                          [--states STATES] [--unit NAME=UNIT]
                          [--time-unit TIME_UNIT] [--x X] [--y Y] [--z Z]
                          --output OUTPUT [--fps FPS]
                          [--duration DURATION | --n-frames N_FRAMES]
                          [--trail TRAIL] [--no-head] [--no-time-label]
                          [--no-markers] [--title TITLE] [--equal-aspect]
                          [--elev ELEV] [--azim AZIM] [--width WIDTH]
                          [--height HEIGHT] [--dpi DPI] [--no-metadata]
                          [--theme {light,dark}] [--decimate {rdp}]
                          [--tolerance-px TOLERANCE_PX]
                          input

positional arguments:
  input                 CSV/TSV file with a header row

options:
  -h, --help            show this help message and exit
  --time TIME           time column (default: time)
  --trajectory-id COLUMN
                        column identifying trajectories (default: whole file
                        is one trajectory)
  --states STATES       comma-separated state columns to read (default: all
                        other columns)
  --unit NAME=UNIT      unit label for a state, repeatable; never inferred
                        from headers
  --time-unit TIME_UNIT
                        unit label of the time column
  --x X                 state on the horizontal axis (default: x)
  --y Y                 state on the vertical axis (default: y)
  --z Z                 optional third state; animates in 3D
  --output OUTPUT, -o OUTPUT
                        .gif or .mp4
  --fps FPS             video frames per second (default: 20.0)
  --duration DURATION   video seconds (default: 5 s worth of frames)
  --n-frames N_FRAMES   number of frames
  --trail TRAIL         show only samples newer than this physical-time span
  --no-head             no current-sample marker
  --no-time-label       no physical-time label
  --no-markers          omit start/end markers
  --title TITLE
  --equal-aspect        same scale on both axes
  --elev ELEV           3D camera elevation, degrees
  --azim AZIM           3D camera azimuth, degrees
  --width WIDTH         inches (default: 6.0)
  --height HEIGHT       inches (default: 5.0)
  --dpi DPI             (default: 120)
  --no-metadata         do not write <output>.metadata.json
  --theme {light,dark}  figure theme (default: light)
  --decimate {rdp}      opt-in: simplify the drawn path in display pixels (2D
                        only; default: every sample)
  --tolerance-px TOLERANCE_PX
                        largest drawn-path deviation with --decimate
```

## `phasepulse validate --help`

```text
usage: phasepulse validate [-h] [--time TIME] [--trajectory-id COLUMN]
                           [--states STATES] [--unit NAME=UNIT]
                           [--time-unit TIME_UNIT]
                           input

positional arguments:
  input                 CSV/TSV file with a header row

options:
  -h, --help            show this help message and exit
  --time TIME           time column (default: time)
  --trajectory-id COLUMN
                        column identifying trajectories (default: whole file
                        is one trajectory)
  --states STATES       comma-separated state columns to read (default: all
                        other columns)
  --unit NAME=UNIT      unit label for a state, repeatable; never inferred
                        from headers
  --time-unit TIME_UNIT
                        unit label of the time column
```


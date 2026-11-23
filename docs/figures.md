# Figures and animations

| Option | Default | Meaning |
|---|---|---|
| `axes` | `("x", "y")` | two or three state names; a third gives a 3D portrait |
| `theme` | `"light"` | `"light"` or `"dark"`; trajectory colours are the same in both |
| `show_markers` | `True` | open circle on the first finite sample, square on the last |
| `elev`, `azim` | 25°, −60° | fixed 3D camera, recorded in metadata |
| `fps` | 20 | playback frames per second (animations) |
| `duration` / `n_frames` | 5 s worth | frame count; give at most one |
| `trail` | none | show only samples newer than this physical-time span |
| `dpi` | 120 | resolution (both siblings use 120) |

Outputs: SVG, PNG and PDF for figures; GIF and MP4 for animations. GIF uses ffmpeg with one fixed
palette when ffmpeg is installed (frames stream, no limit), and otherwise a Pillow fallback with the
same palette, capped at 300 frames. The metadata records which encoder ran. All files are staged under a temporary name and published together with their
metadata, so a failed write leaves nothing behind.

**3D limitation:** Matplotlib's `mplot3d` orders whole trajectories by their nearest point, so
crossing 3D curves can be drawn in the wrong front/back order. The metadata records
`render.depth_sorting = "per-trajectory (approximate)"`.

![Dark theme](assets/preview-orbit-dark.png)

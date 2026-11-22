# Decimation (opt-in)

By default every sample is drawn. PhasePulse also disables Matplotlib's own path simplification,
and the metadata says `"decimation": "none"`.

With `decimate="rdp"` (CLI `--decimate rdp`) the **drawn path** of a 2D portrait is simplified in
display pixels:

- Ramer–Douglas–Peucker per gap-free run, with tolerance `tolerance_px` (default 0.5 px);
- always kept: both ends of every run, each run's first minimum and maximum of x and y, and time
  order;
- the metadata records the method, vertices before and after, the **measured** maximum deviation
  in pixels, and the viewport (axes size in pixels, limits, figure size, dpi).

The time cursor, the head marker and frame times always use the raw samples. In animations,
partial paths force the window's first and last (cursor) samples, so their deviation is at most
twice the tolerance.

!!! warning "Topology is not preserved"
    Loops or crossings smaller than the tolerance can disappear. The test suite contains examples
    of both (`tests/test_lod.py`). Use full resolution when the shape of small loops matters.

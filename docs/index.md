# PhasePulse

Reproducible 2D/3D phase-space figures and movies from **precomputed**, labelled dynamical
trajectories.

![Phase portrait of examples/phase_orbit.csv](assets/preview-orbit-light.png)

PhasePulse reads trajectories that a solver, simulator or experiment already produced, and draws
the selected states against each other. It never integrates, interpolates, reorders or analyses
data. Every output comes with a `<file>.metadata.json` sidecar stating exactly what was drawn.

!!! warning "Pre-release"
    Version `0.1.0.dev0`, not published. The logo and name are provisional (name and trademark
    check pending). GIF output is capped at 300 frames because Pillow keeps every GIF frame in
    memory; this is an open deviation from the streaming rule (see [Limits](limits.md)).

```bash
phasepulse plot examples/phase_orbit.csv --x x --y y --trajectory-id trajectory -o orbit.svg
phasepulse animate examples/phase_orbit.csv --trajectory-id trajectory --fps 10 --duration 4 -o orbit.gif
```

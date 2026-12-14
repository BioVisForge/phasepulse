# Existing tools and what PhasePulse must not duplicate

Before code, compare an end-to-end 2D and 3D trajectory visualization against:

- DynamicalSystems.jl visualization / Makie: https://juliadynamics.github.io/DynamicalSystems.jl/stable/visualizations/
- pynamicalsys: https://pynamicalsys.readthedocs.io/en/latest/
- Matplotlib animations: https://matplotlib.org/stable/api/animation_api.html
- Plotly interactive line3d/line plots: https://plotly.com/python/3d-line-plots/
- Existing `phaseportrait` Python package: https://pypi.org/project/phaseportrait/

Competitors may already support overlapping plotting. Do **not** claim novelty because PhasePulse draws a 3D curve. Differentiate by an input-neutral, repeatable, high-performance file-to-figure/video package with robust scientific time/gap semantics, Rust kernels where justified, consistent biological-science UX, reproducible exports and minimal dependency friction.

Log candidate workflows, actual supported features and missing capability with source links. If existing tool solves a feature well, integrate or depend on it instead of reimplementing. Do not bundle numerical-analysis backends.

Naming is provisional; verify PhasePulse against PyPI, crates.io, GitHub and relevant project/trademark references before shipping. A search-result absence is not proof of availability.

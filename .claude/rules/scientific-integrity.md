---
description: Preserve correct scientific semantics in trajectories and figures
paths:
  - "src/**/*.py"
  - "rust/**/*.rs"
  - "tests/**/*"
  - "examples/**/*"
---
# Scientific integrity

- Precomputed trajectories are data, **not evidence of governing vector fields or stability**. Never add inferred flow arrows that suggest known derivatives.
- All line connectivity follows observed order in strictly increasing time, not sorting by x/y or coordinate magnitude.
- For each trajectory, preserve irregular timestamps. Duplicate timestamps are errors by default; explicit policies must be visible in metadata.
- Nonfinite coordinates split rendering segments, not joined by interpolation, unless an explicit optional gap policy is selected.
- Keep physical time distinct from frame index, video wall-clock duration, and geometric arc length.
- Use fixed scale/axes/camera by default across animations. Explain when autoscale is enabled.
- Never automatically convert discrete trajectories into continuous interpolation, or claim a time-equal movie if times are irregular unless resampling method is explicit.
- Units are visual labels, not arithmetic assumptions. Document transforms and preserve provenance.
- Projections may hide geometry, self-intersections and separation. Do not claim a projection preserves topology or dynamics.
- Explicitly test 2D and 3D edge conditions, very large/small values, near-identical time points, and sparse measurements.

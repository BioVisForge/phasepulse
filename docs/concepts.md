# Concepts: time, gaps and frames

## Samples are data, not a model

A trajectory is a sequence of samples `(t_k, x_k)`. PhasePulse draws the samples in their recorded
order. It does not infer a vector field, stability, an attractor or a velocity from them.

## Time

- Time must be finite and **strictly increasing within each trajectory**. Duplicate or decreasing
  times are errors (CLI exit code 2) that name the trajectory, the sample and the file line.
  PhasePulse never sorts samples.
- Trajectories are independent. Each keeps its own length and its own, possibly irregular, time
  grid. Nothing is padded or resampled.

## Gaps

A sample whose selected coordinates are not all finite (NaN or ±inf) is a gap. Lines stop at gaps
and are never bridged. A finite sample isolated between gaps is drawn as a point. Gap counts per
trajectory are recorded in the metadata.

## Animation frames

- Frame `k` of `n` shows physical time `t_min + k·(t_max − t_min)/(n − 1)`, where `[t_min, t_max]`
  is the range shared by **all** trajectories. Time is never rescaled per trajectory.
- `fps` only sets playback speed. Video seconds are `k / fps`.
- In each frame, a trajectory is drawn up to and including its **cursor sample**: the last sample
  with `t ≤` the frame time. Nothing is interpolated to the frame time.
- A trajectory is not drawn before its first sample. After its last sample it is frozen and shows
  the end marker. If the cursor sample is in a gap, no head marker is shown.
- The physical time is shown in the axes title. The axes layout is computed once and fixed for
  the whole animation. A static plot without a title does not reserve that title line, so its axes
  are slightly taller. Rendered with the same layout, the last frame's plotting area matches the
  static figure pixel for pixel (tested).

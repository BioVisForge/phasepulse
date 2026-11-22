# Performance and fidelity test protocol

Performance is an end-to-end scientific usability property, not a Rust marketing claim.

## Dataset axes

1. Small: 3 trajectories × 100 points × 2 states; overhead/CLI usability.
2. Medium: 100 × 10,000 × 3 (3 million numeric coordinates); smooth, sharp turn and gaps.
3. Large: 1,000 × 10,000 × 3 (30 million coordinates); storage, per-frame geometry and memory.
4. Out-of-core exploratory: at least 1e8 scalar samples **only if host resources allow**. Log inability instead of faking result.
5. Ragged: varying lengths and timestamps, irregular spacing, unaligned sample grids.
6. Worst case: high-frequency trajectory, loops/crossings, short sharp spikes, many gaps, huge coordinate ranges.

## Metrics

Collect ingestion wall time; validation time; geometry preparation time; Python/Rust conversion copies and time; frame rendering time; total encoding time; peak RSS; input/output bytes; FPS; CPU threads; OS/CPU/RAM; package versions, dataset seed, image dimensions, dtype, selected states and viewport.

Separate native computation throughput from end-to-end render throughput. Report median and spread after warmup, with at least 3 repeats for nontrivial benches. Explain cold starts.

## Scientific fidelity

Compare displayed points/segments against raw trajectory ground truth. Preserve endpoints, finite-run boundaries, time ordering and extrema under explicit modes. Ramer-Douglas-Peucker or pixel-space simplification can remove meaningful loops/crossings; specify error metrics and show counterexamples. For scientifically sensitive data, allow full fidelity or a conservative decimation threshold. Do not infer that a simplified path is topologically equivalent.

A speedup benchmark is invalid if the native version performs less work, uses lower quality or omits encoding time while the baseline includes it. Always offer raw/full-resolution export or inspect mode when practical.

## Release gate

No fabricated minimum speed multiplier. No unbounded per-frame memory. Publish measured performance envelopes and honest resource limitations. Performance regressions require a recorded decision.

//! Opt-in, fidelity-bounded decimation of drawn paths (level of detail).
//!
//! Ramer-Douglas-Peucker in **display pixels**, applied independently to each gap-free run
//! (segment). Always kept: both ends of every run, and within each run the first occurrence of the
//! minimum and maximum of each of the two selected coordinates. Kept rows stay in input (time)
//! order. The reported `max_deviation_px` is *measured*: the largest distance from any dropped
//! vertex to the chord between the kept vertices around it.
//!
//! The simplified path is **not** topologically equivalent to the original: loops or crossings
//! smaller than the tolerance can disappear.

/// Row-major 2x3 affine map from data to display pixels: `[a, b, c, d, e, f]` with
/// `px = a*x + c*y + e`, `py = b*x + d*y + f` (Matplotlib's `get_matrix()` layout).
pub type Affine = [f64; 6];

/// Result of [`decimate`].
#[derive(Debug, Clone, PartialEq)]
pub struct Decimated {
    /// Kept global rows, ascending.
    pub kept: Vec<i64>,
    /// Vertices in all runs before decimation.
    pub vertices_before: usize,
    /// Vertices kept.
    pub vertices_after: usize,
    /// Largest measured distance (pixels) from a dropped vertex to its replacement chord.
    pub max_deviation_px: f64,
}

/// Invalid decimation request.
#[derive(Debug, Clone, PartialEq)]
pub enum LodError {
    /// Tolerance not finite and > 0.
    Tolerance,
    /// Inconsistent shapes, column out of range, or segment outside `values`.
    Shape,
}

/// Opt-in, fidelity-bounded simplification of the drawn path of `values[:, columns]`.
///
/// Ramer-Douglas-Peucker in **display pixels** (through `affine`), applied independently to each run
/// `[seg_start[i], seg_stop[i])`, which callers obtain from [`crate::geometry::segments`], so gaps are
/// never bridged. Always kept: both ends of every run and each run's first minimum and maximum of each
/// selected coordinate. Kept rows stay in time order. `max_deviation_px` is **measured** over every
/// dropped vertex. Only the drawn path changes: time and cursors are untouched, and no new point is
/// ever created (no interpolation). The simplified path is **not** claimed to be topologically
/// equivalent.
///
/// `values` is a row-major `[n_samples, n_states]` buffer in the user's units; `tolerance_px` and the
/// reported deviation are in pixels. No time is read. **Precondition:** every selected coordinate
/// inside a run is finite, as [`crate::geometry::segments`] guarantees, and so is `affine`. NaN and
/// ±inf are **not** re-checked and are not reported as errors: the result is then meaningless, and a
/// non-finite vertex can be dropped, which would bridge a gap.
///
/// # Errors
/// [`LodError::Tolerance`] unless `tolerance_px` is finite and `> 0`; [`LodError::Shape`] for
/// inconsistent inputs.
///
/// ```
/// use _rust::lod::decimate;
/// let line: Vec<f64> = (0..100).flat_map(|i| [i as f64, 0.0]).collect();
/// let identity = [1.0, 0.0, 0.0, 1.0, 0.0, 0.0];
/// let d = decimate(&line, 2, &[0], &[100], [0, 1], &identity, 0.5).unwrap();
/// assert_eq!(d.kept, vec![0, 99]); // a straight line keeps only its ends
/// assert!(d.max_deviation_px <= 0.5);
/// ```
pub fn decimate(
    values: &[f64],
    n_states: usize,
    seg_start: &[i64],
    seg_stop: &[i64],
    columns: [usize; 2],
    affine: &Affine,
    tolerance_px: f64,
) -> Result<Decimated, LodError> {
    if !(tolerance_px.is_finite() && tolerance_px > 0.0) {
        return Err(LodError::Tolerance);
    }
    if n_states == 0
        || values.len() % n_states != 0
        || seg_start.len() != seg_stop.len()
        || columns.iter().any(|&c| c >= n_states)
    {
        return Err(LodError::Shape);
    }
    let n_rows = values.len() / n_states;
    let px = |row: usize| -> (f64, f64) {
        let (x, y) = (
            values[row * n_states + columns[0]],
            values[row * n_states + columns[1]],
        );
        (
            affine[0] * x + affine[2] * y + affine[4],
            affine[1] * x + affine[3] * y + affine[5],
        )
    };
    let mut out = Decimated {
        kept: Vec::new(),
        vertices_before: 0,
        vertices_after: 0,
        max_deviation_px: 0.0,
    };
    let mut keep: Vec<bool> = Vec::new();
    let mut stack: Vec<(usize, usize)> = Vec::new();
    for (&a, &b) in seg_start.iter().zip(seg_stop) {
        let (a, b) = (
            usize::try_from(a).map_err(|_| LodError::Shape)?,
            usize::try_from(b).map_err(|_| LodError::Shape)?,
        );
        if a >= b || b > n_rows {
            return Err(LodError::Shape);
        }
        let n = b - a;
        out.vertices_before += n;
        if n <= 2 {
            out.kept.extend((a..b).map(|r| r as i64));
            continue;
        }
        keep.clear();
        keep.resize(n, false);
        // Forced: run ends and first occurrence of min/max of each selected coordinate.
        keep[0] = true;
        keep[n - 1] = true;
        for &c in &columns {
            let (mut lo, mut hi) = (0usize, 0usize);
            for i in 1..n {
                let v = values[(a + i) * n_states + c];
                if v < values[(a + lo) * n_states + c] {
                    lo = i;
                }
                if v > values[(a + hi) * n_states + c] {
                    hi = i;
                }
            }
            keep[lo] = true;
            keep[hi] = true;
        }
        // RDP between consecutive forced vertices (iterative: no recursion depth limit).
        let forced: Vec<usize> = (0..n).filter(|&i| keep[i]).collect();
        for w in forced.windows(2) {
            stack.push((w[0], w[1]));
        }
        while let Some((lo, hi)) = stack.pop() {
            if hi - lo < 2 {
                continue;
            }
            let (p0, p1) = (px(a + lo), px(a + hi));
            let (mut far, mut far_d) = (lo, -1.0f64);
            for i in lo + 1..hi {
                let d = segment_distance(px(a + i), p0, p1);
                if d > far_d {
                    far_d = d;
                    far = i;
                }
            }
            if far_d > tolerance_px {
                keep[far] = true;
                stack.push((lo, far));
                stack.push((far, hi));
            }
        }
        // Measure the deviation actually incurred.
        let kept: Vec<usize> = (0..n).filter(|&i| keep[i]).collect();
        for w in kept.windows(2) {
            let (p0, p1) = (px(a + w[0]), px(a + w[1]));
            for i in w[0] + 1..w[1] {
                out.max_deviation_px =
                    out.max_deviation_px
                        .max(segment_distance(px(a + i), p0, p1));
            }
        }
        out.kept.extend(kept.iter().map(|&i| (a + i) as i64));
    }
    out.vertices_after = out.kept.len();
    Ok(out)
}

/// Euclidean distance from `p` to the closed segment `a`-`b` (to `a` if the segment is a point).
fn segment_distance(p: (f64, f64), a: (f64, f64), b: (f64, f64)) -> f64 {
    let (dx, dy) = (b.0 - a.0, b.1 - a.1);
    let len2 = dx * dx + dy * dy;
    let t = if len2 > 0.0 {
        (((p.0 - a.0) * dx + (p.1 - a.1) * dy) / len2).clamp(0.0, 1.0)
    } else {
        0.0
    };
    (p.0 - a.0 - t * dx).hypot(p.1 - a.1 - t * dy)
}

#[cfg(test)]
mod tests {
    use super::*;

    const ID: Affine = [1.0, 0.0, 0.0, 1.0, 0.0, 0.0];

    fn xy(points: &[(f64, f64)]) -> Vec<f64> {
        points.iter().flat_map(|&(x, y)| [x, y]).collect()
    }

    fn run(points: &[(f64, f64)], tol: f64) -> Decimated {
        let v = xy(points);
        decimate(&v, 2, &[0], &[points.len() as i64], [0, 1], &ID, tol).unwrap()
    }

    #[test]
    fn straight_line_keeps_only_endpoints() {
        let pts: Vec<(f64, f64)> = (0..100).map(|i| (i as f64, 0.0)).collect();
        let d = run(&pts, 0.5);
        // x extrema are the endpoints; y is constant so its extrema are the first sample.
        assert_eq!(d.kept, vec![0, 99]);
        assert_eq!((d.vertices_before, d.vertices_after), (100, 2));
        assert!(d.max_deviation_px < 1e-12); // collinear: only float rounding remains
    }

    #[test]
    fn corner_beyond_tolerance_is_kept() {
        let mut pts: Vec<(f64, f64)> = (0..=10).map(|i| (i as f64, 0.0)).collect();
        pts.extend((1..=10).map(|i| (10.0, i as f64)));
        let d = run(&pts, 0.5);
        assert!(d.kept.contains(&10), "corner dropped: {:?}", d.kept);
    }

    #[test]
    fn small_wiggle_within_tolerance_is_dropped_and_deviation_reported() {
        let pts = [(0.0, 0.0), (1.0, 0.3), (2.0, 0.0), (3.0, 0.0), (4.0, 0.0)];
        // y max (row 1) is an extremum and therefore kept; deviation of the others is 0.
        let d = run(&pts, 0.5);
        assert!(d.kept.contains(&1));
        let pts = [
            (0.0, 0.0),
            (1.0, 0.0),
            (2.0, 0.2),
            (3.0, 0.3),
            (4.0, 0.2),
            (5.0, 0.0),
            (6.0, 0.0),
            (7.0, 0.31),
        ];
        let d = run(&pts, 0.5);
        assert!(d.max_deviation_px <= 0.5);
        assert!(d.vertices_after < d.vertices_before);
    }

    #[test]
    fn extrema_are_always_kept_even_inside_tolerance() {
        // A 0.1 px spike is far below the tolerance but is the run's y maximum.
        let mut pts: Vec<(f64, f64)> = (0..50).map(|i| (i as f64, 0.0)).collect();
        pts[25].1 = 0.1;
        pts[30].1 = -0.05;
        let d = run(&pts, 5.0);
        assert_eq!(d.kept, vec![0, 25, 30, 49]);
    }

    #[test]
    fn every_run_keeps_its_boundaries_and_runs_stay_separate() {
        let v = xy(&[
            (0.0, 0.0),
            (1.0, 0.0),
            (2.0, 0.0),
            (10.0, 0.0),
            (11.0, 0.0),
            (12.0, 0.0),
        ]);
        let d = decimate(&v, 2, &[0, 3], &[3, 6], [0, 1], &ID, 1.0).unwrap();
        assert_eq!(d.kept, vec![0, 2, 3, 5]);
    }

    #[test]
    fn short_runs_and_isolated_points_are_kept_whole() {
        let v = xy(&[(0.0, 0.0), (5.0, 5.0), (6.0, 6.0)]);
        let d = decimate(&v, 2, &[0, 1], &[1, 3], [0, 1], &ID, 1.0).unwrap();
        assert_eq!(d.kept, vec![0, 1, 2]);
    }

    #[test]
    fn tolerance_is_in_pixels_through_the_affine() {
        // y wiggle of 0.01 data units; at 100 px per unit that is 1 px (kept at tol 0.5),
        // at 10 px per unit it is 0.1 px (dropped). x-extrema are the ends.
        let pts: Vec<(f64, f64)> = (0..21)
            .map(|i| (i as f64, if i == 7 { 0.01 } else { 0.0 }))
            .collect();
        let v = xy(&pts);
        let fine = decimate(
            &v,
            2,
            &[0],
            &[21],
            [0, 1],
            &[1.0, 0.0, 0.0, 100.0, 0.0, 0.0],
            0.5,
        )
        .unwrap();
        let coarse = decimate(
            &v,
            2,
            &[0],
            &[21],
            [0, 1],
            &[1.0, 0.0, 0.0, 10.0, 0.0, 0.0],
            0.5,
        )
        .unwrap();
        assert!(fine.kept.contains(&7));
        assert!(coarse.kept.contains(&7)); // still kept: it is the y maximum (extremum rule)
        let pts2: Vec<(f64, f64)> = (0..21)
            .map(|i| {
                (
                    i as f64,
                    if i == 7 {
                        0.01
                    } else if i == 3 {
                        0.02
                    } else {
                        0.0
                    },
                )
            })
            .collect();
        let v2 = xy(&pts2);
        let coarse2 = decimate(
            &v2,
            2,
            &[0],
            &[21],
            [0, 1],
            &[1.0, 0.0, 0.0, 10.0, 0.0, 0.0],
            0.5,
        )
        .unwrap();
        let fine2 = decimate(
            &v2,
            2,
            &[0],
            &[21],
            [0, 1],
            &[1.0, 0.0, 0.0, 100.0, 0.0, 0.0],
            0.5,
        )
        .unwrap();
        assert!(!coarse2.kept.contains(&7)); // 0.1 px: dropped
        assert!(fine2.kept.contains(&7)); // 1 px: kept
    }

    #[test]
    fn rejects_bad_requests() {
        let v = xy(&[(0.0, 0.0), (1.0, 1.0)]);
        for tol in [0.0, -1.0, f64::NAN, f64::INFINITY] {
            assert_eq!(
                decimate(&v, 2, &[0], &[2], [0, 1], &ID, tol),
                Err(LodError::Tolerance)
            );
        }
        assert_eq!(
            decimate(&v, 2, &[0], &[3], [0, 1], &ID, 1.0),
            Err(LodError::Shape)
        );
        assert_eq!(
            decimate(&v, 2, &[0], &[2], [0, 2], &ID, 1.0),
            Err(LodError::Shape)
        );
        assert_eq!(
            decimate(&v, 2, &[0, 1], &[2], [0, 1], &ID, 1.0),
            Err(LodError::Shape)
        );
    }

    fn dist(p: (f64, f64), a: (f64, f64), b: (f64, f64)) -> f64 {
        let (dx, dy) = (b.0 - a.0, b.1 - a.1);
        let len2 = dx * dx + dy * dy;
        let t = if len2 == 0.0 {
            0.0
        } else {
            (((p.0 - a.0) * dx + (p.1 - a.1) * dy) / len2).clamp(0.0, 1.0)
        };
        ((p.0 - a.0 - t * dx).powi(2) + (p.1 - a.1 - t * dy).powi(2)).sqrt()
    }

    proptest::proptest! {
        /// Independent check: every dropped vertex lies within the tolerance of the chord between
        /// its kept neighbours; ends and extrema are kept; order is preserved; reported max matches.
        #[test]
        fn deviation_bound_and_invariants_hold(
            ys in proptest::collection::vec(-20.0f64..20.0, 3..300),
            tol in 0.05f64..5.0,
            sx in 0.5f64..50.0,
        ) {
            let pts: Vec<(f64, f64)> = ys.iter().enumerate().map(|(i, &y)| (i as f64 * 0.37, y)).collect();
            let v = xy(&pts);
            let aff = [sx, 0.0, 0.0, -sx * 0.5, 3.0, 400.0]; // includes a flipped y axis
            let d = decimate(&v, 2, &[0], &[pts.len() as i64], [0, 1], &aff, tol).unwrap();
            let px = |i: usize| (aff[0] * pts[i].0 + aff[2] * pts[i].1 + aff[4], aff[1] * pts[i].0 + aff[3] * pts[i].1 + aff[5]);
            let kept: Vec<usize> = d.kept.iter().map(|&k| k as usize).collect();
            proptest::prop_assert!(kept.windows(2).all(|w| w[0] < w[1]));
            proptest::prop_assert_eq!(kept[0], 0);
            proptest::prop_assert_eq!(*kept.last().unwrap(), pts.len() - 1);
            let argmax = |f: &dyn Fn(usize) -> f64| (0..pts.len()).fold(0, |b, i| if f(i) > f(b) { i } else { b });
            for idx in [argmax(&|i| pts[i].1), argmax(&|i| -pts[i].1)] {
                proptest::prop_assert!(kept.contains(&idx));
            }
            let mut worst: f64 = 0.0;
            for w in kept.windows(2) {
                for i in w[0] + 1..w[1] {
                    worst = worst.max(dist(px(i), px(w[0]), px(w[1])));
                }
            }
            proptest::prop_assert!(worst <= tol + 1e-9, "worst {} > tol {}", worst, tol);
            proptest::prop_assert!((worst - d.max_deviation_px).abs() <= 1e-9);
        }
    }
}

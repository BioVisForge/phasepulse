//! Gap-aware segment geometry and finite bounds.
//!
//! `values` is a row-major `[n_samples, n_states]` buffer. Only the selected `columns` matter: a
//! sample is drawable when all of its selected coordinates are finite. Segments are maximal runs of
//! drawable samples inside one trajectory, in input order. Runs of length one (isolated points) are
//! kept so callers can draw them as markers instead of silently dropping data.

use crate::trajectory::ranges;

/// Segment table and per-trajectory missingness counts.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct Segments {
    /// Global start row of each segment (inclusive).
    pub start: Vec<i64>,
    /// Global stop row of each segment (exclusive).
    pub stop: Vec<i64>,
    /// Owning trajectory of each segment.
    pub trajectory: Vec<i64>,
    /// Per trajectory: samples with at least one NaN selected coordinate.
    pub nan_samples: Vec<i64>,
    /// Per trajectory: samples with a ±inf (and no NaN) selected coordinate.
    pub inf_samples: Vec<i64>,
}

/// Invalid geometry request.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum GeometryError {
    /// `values.len()` is not `n_samples * n_states` for the offsets given.
    Shape,
    /// A selected column index is `>= n_states`.
    Column(usize),
}

fn check(values: &[f64], n_states: usize, columns: &[usize]) -> Result<(), GeometryError> {
    if n_states == 0 || values.len() % n_states != 0 {
        return Err(GeometryError::Shape);
    }
    if let Some(&bad) = columns.iter().find(|&&c| c >= n_states) {
        return Err(GeometryError::Column(bad));
    }
    Ok(())
}

/// Split every trajectory into maximal runs of samples whose **selected** coordinates are all finite.
///
/// `values` is a row-major `[n_samples, n_states]` buffer of state values in the user's units;
/// `columns` selects the states to draw. Layout: trajectories are concatenated; trajectory `j` owns global rows
/// `offsets[j]..offsets[j + 1]` (validated by [`crate::trajectory::validate_offsets`]). A sample with any selected coordinate NaN or ±inf is
/// a **gap**: runs end before it and never bridge it, and runs never cross a trajectory boundary.
/// Length-1 runs (isolated finite samples) are kept so they can be drawn as points. NaN and inf
/// samples are counted separately per trajectory (a sample with both counts as NaN). Nothing is
/// interpolated, reordered or decimated.
///
/// # Errors
/// [`GeometryError::Shape`] if `values.len()` does not match `n_states` and `offsets`;
/// [`GeometryError::Column`] if a selected column is `>= n_states`.
///
/// ```
/// use _rust::geometry::segments;
/// let nan = f64::NAN;
/// // x of the third sample is missing: two runs, and the gap is not bridged.
/// let values = [0.0, 0.0, 1.0, 1.0, nan, 2.0, 3.0, 3.0, 4.0, 4.0];
/// let s = segments(&values, 2, &[0, 5], &[0, 1]).unwrap();
/// assert_eq!((s.start, s.stop, s.nan_samples), (vec![0, 3], vec![2, 5], vec![1]));
/// ```
pub fn segments(
    values: &[f64],
    n_states: usize,
    offsets: &[i64],
    columns: &[usize],
) -> Result<Segments, GeometryError> {
    check(values, n_states, columns)?;
    if offsets.last().map(|&n| n as usize) != Some(values.len() / n_states) {
        return Err(GeometryError::Shape);
    }
    let n_traj = offsets.len().saturating_sub(1);
    let mut out = Segments {
        nan_samples: vec![0; n_traj],
        inf_samples: vec![0; n_traj],
        ..Segments::default()
    };
    for (j, start, stop) in ranges(offsets) {
        let mut run_start: Option<usize> = None;
        for row in start..stop {
            let sample = &values[row * n_states..(row + 1) * n_states];
            let mut has_nan = false;
            let mut has_inf = false;
            for &c in columns {
                let v = sample[c];
                has_nan |= v.is_nan();
                has_inf |= v.is_infinite();
            }
            if has_nan {
                out.nan_samples[j] += 1;
            } else if has_inf {
                out.inf_samples[j] += 1;
            }
            match (has_nan || has_inf, run_start) {
                (false, None) => run_start = Some(row),
                (true, Some(a)) => {
                    out.push(j, a, row);
                    run_start = None;
                }
                _ => {}
            }
        }
        if let Some(a) = run_start {
            out.push(j, a, stop);
        }
    }
    Ok(out)
}

impl Segments {
    fn push(&mut self, trajectory: usize, start: usize, stop: usize) {
        self.trajectory.push(trajectory as i64);
        self.start.push(start as i64);
        self.stop.push(stop as i64);
    }
}

/// Min/max of each selected column over **drawable** samples only.
///
/// A sample counts only if all its selected coordinates are finite, so axis limits match the drawn
/// geometry (a finite `y` next to a missing `x` does not widen the y-limits). Returns `(NaN, NaN)` for
/// a selection with no drawable sample. Values are in the user's units.
///
/// `values` is a row-major `[n_samples, n_states]` buffer and `columns` selects the states. Time is
/// not an input. NaN and ±inf samples are gaps and are skipped. Every finite bound is a value present
/// in the input: nothing is interpolated.
///
/// # Errors
/// [`GeometryError::Shape`] or [`GeometryError::Column`], as for [`segments`].
///
/// ```
/// use _rust::geometry::finite_bounds;
/// let values = [f64::NAN, -2.0, -3.0, 5.0, 0.5, 4.0];
/// assert_eq!(finite_bounds(&values, 2, &[0, 1]).unwrap(), vec![(-3.0, 0.5), (4.0, 5.0)]);
/// ```
pub fn finite_bounds(
    values: &[f64],
    n_states: usize,
    columns: &[usize],
) -> Result<Vec<(f64, f64)>, GeometryError> {
    check(values, n_states, columns)?;
    let mut bounds = vec![(f64::INFINITY, f64::NEG_INFINITY); columns.len()];
    for sample in values.chunks_exact(n_states) {
        if !columns.iter().all(|&c| sample[c].is_finite()) {
            continue;
        }
        for (b, &c) in bounds.iter_mut().zip(columns) {
            b.0 = b.0.min(sample[c]);
            b.1 = b.1.max(sample[c]);
        }
    }
    Ok(bounds
        .into_iter()
        .map(|(lo, hi)| {
            if lo > hi {
                (f64::NAN, f64::NAN)
            } else {
                (lo, hi)
            }
        })
        .collect())
}

/// Clipped segment table (same layout as the `start/stop/trajectory` part of [`Segments`]).
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct Clipped {
    /// Global start row of each clipped segment (inclusive).
    pub start: Vec<i64>,
    /// Global stop row of each clipped segment (exclusive).
    pub stop: Vec<i64>,
    /// Owning trajectory of each clipped segment.
    pub trajectory: Vec<i64>,
}

/// Clip gap-split segments to a per-trajectory row window `[lo[j], hi[j])`.
///
/// Used once per animation frame: `hi[j]` is one past the cursor row (the last sample with
/// `t <= frame time`), so the drawn path ends **at** the cursor sample, never at an interpolated
/// point. `lo[j]` is the trajectory start or the trail's first row. Segments are only shortened or
/// dropped, never extended, joined or reordered, so gaps stay gaps.
///
/// All inputs are row and trajectory indices (no units; integers, so no NaN or ±inf). State values are
/// not read: NaN/±inf gaps are already encoded by the segment boundaries from [`segments`].
///
/// # Errors
/// [`GeometryError::Shape`] if the segment arrays differ in length, the windows `lo`/`hi` differ in
/// length, or a segment names a trajectory without a window.
///
/// ```
/// use _rust::geometry::clip_segments;
/// // Runs [0, 8) and [11, 21) of one trajectory; cursor on row 15.
/// let c = clip_segments(&[0, 11], &[8, 21], &[0, 0], &[0], &[16]).unwrap();
/// assert_eq!((c.start, c.stop), (vec![0, 11], vec![8, 16]));
/// ```
pub fn clip_segments(
    start: &[i64],
    stop: &[i64],
    trajectory: &[i64],
    lo: &[i64],
    hi: &[i64],
) -> Result<Clipped, GeometryError> {
    let n = start.len();
    if stop.len() != n || trajectory.len() != n || lo.len() != hi.len() {
        return Err(GeometryError::Shape);
    }
    let mut out = Clipped::default();
    for i in 0..n {
        let j = usize::try_from(trajectory[i]).map_err(|_| GeometryError::Shape)?;
        let (&w_lo, &w_hi) = lo.get(j).zip(hi.get(j)).ok_or(GeometryError::Shape)?;
        let a = start[i].max(w_lo);
        let b = stop[i].min(w_hi);
        if a < b {
            out.start.push(a);
            out.stop.push(b);
            out.trajectory.push(trajectory[i]);
        }
    }
    Ok(out)
}

#[cfg(test)]
mod tests {
    use super::*;

    const NAN: f64 = f64::NAN;
    const INF: f64 = f64::INFINITY;

    /// Two-state rows from (x, y) pairs.
    fn rows(pairs: &[(f64, f64)]) -> Vec<f64> {
        pairs.iter().flat_map(|&(x, y)| [x, y]).collect()
    }

    fn spans(s: &Segments) -> Vec<(i64, i64, i64)> {
        (0..s.start.len())
            .map(|i| (s.trajectory[i], s.start[i], s.stop[i]))
            .collect()
    }

    #[test]
    fn contiguous_finite_is_one_segment() {
        let v = rows(&[(0.0, 0.0), (1.0, 1.0), (2.0, 0.5)]);
        let s = segments(&v, 2, &[0, 3], &[0, 1]).unwrap();
        assert_eq!(spans(&s), vec![(0, 0, 3)]);
        assert_eq!((s.nan_samples, s.inf_samples), (vec![0], vec![0]));
    }

    #[test]
    fn nan_splits_segment_like_gap_fixture() {
        // Mirrors examples/phase_with_gaps.csv: 21 rows, x is NaN at rows 8, 9, 10.
        let pairs: Vec<(f64, f64)> = (0..21)
            .map(|k| (if (8..=10).contains(&k) { NAN } else { k as f64 }, 1.0))
            .collect();
        let s = segments(&rows(&pairs), 2, &[0, 21], &[0, 1]).unwrap();
        assert_eq!(spans(&s), vec![(0, 0, 8), (0, 11, 21)]);
        assert_eq!(s.nan_samples, vec![3]);
    }

    #[test]
    fn isolated_point_is_singleton() {
        let v = rows(&[(0.0, 0.0), (NAN, 0.0), (2.0, 2.0), (NAN, 0.0), (4.0, 4.0)]);
        let s = segments(&v, 2, &[0, 5], &[0, 1]).unwrap();
        assert_eq!(spans(&s), vec![(0, 0, 1), (0, 2, 3), (0, 4, 5)]);
    }

    #[test]
    fn segments_never_cross_trajectories() {
        let v = rows(&[(0.0, 0.0), (1.0, 1.0), (5.0, 5.0), (6.0, 6.0)]);
        let s = segments(&v, 2, &[0, 2, 4], &[0, 1]).unwrap();
        assert_eq!(spans(&s), vec![(0, 0, 2), (1, 2, 4)]);
        assert_eq!(s.nan_samples, vec![0, 0]);
    }

    #[test]
    fn segments_follow_input_order() {
        // Values deliberately non-monotone: no sorting by coordinate may happen.
        let v = rows(&[(3.0, 0.0), (1.0, 9.0), (2.0, -4.0)]);
        let s = segments(&v, 2, &[0, 3], &[1, 0]).unwrap();
        assert_eq!(spans(&s), vec![(0, 0, 3)]);
    }

    #[test]
    fn unselected_nan_column_ignored() {
        let v = vec![0.0, 0.0, NAN, 1.0, 1.0, NAN];
        let s = segments(&v, 3, &[0, 2], &[0, 1]).unwrap();
        assert_eq!(spans(&s), vec![(0, 0, 2)]);
        assert_eq!(s.nan_samples, vec![0]);
    }

    #[test]
    fn leading_and_trailing_gaps() {
        let v = rows(&[(NAN, 0.0), (1.0, 1.0), (2.0, 2.0), (0.0, INF)]);
        let s = segments(&v, 2, &[0, 4], &[0, 1]).unwrap();
        assert_eq!(spans(&s), vec![(0, 1, 3)]);
        assert_eq!((s.nan_samples, s.inf_samples), (vec![1], vec![1]));
    }

    #[test]
    fn all_nan_trajectory_has_no_segments() {
        let v = rows(&[(NAN, 0.0), (NAN, 1.0), (1.0, 1.0), (2.0, 2.0)]);
        let s = segments(&v, 2, &[0, 2, 4], &[0, 1]).unwrap();
        assert_eq!(spans(&s), vec![(1, 2, 4)]);
        assert_eq!(s.nan_samples, vec![2, 0]);
    }

    #[test]
    fn inf_counted_separately_and_nan_wins() {
        let v = rows(&[(INF, 0.0), (-INF, NAN), (0.0, 0.0)]);
        let s = segments(&v, 2, &[0, 3], &[0, 1]).unwrap();
        assert_eq!(spans(&s), vec![(0, 2, 3)]);
        assert_eq!((s.nan_samples, s.inf_samples), (vec![1], vec![1]));
    }

    #[test]
    fn rejects_column_out_of_range() {
        let v = rows(&[(0.0, 0.0)]);
        assert_eq!(
            segments(&v, 2, &[0, 1], &[0, 2]),
            Err(GeometryError::Column(2))
        );
        assert_eq!(finite_bounds(&v, 2, &[5]), Err(GeometryError::Column(5)));
    }

    #[test]
    fn rejects_bad_shape() {
        assert_eq!(
            segments(&[0.0, 1.0, 2.0], 2, &[0, 1], &[0]),
            Err(GeometryError::Shape)
        );
        assert_eq!(finite_bounds(&[], 0, &[]), Err(GeometryError::Shape));
    }

    #[test]
    fn bounds_cover_only_drawable_samples() {
        // Rows 0 and 1 are not drawn (a selected coordinate is nonfinite), so neither their
        // finite x=1 nor their finite y=-2 may widen the limits.
        let v = rows(&[(NAN, -2.0), (1.0, INF), (-3.0, 5.0), (0.5, 4.0)]);
        assert_eq!(
            finite_bounds(&v, 2, &[0, 1]).unwrap(),
            vec![(-3.0, 0.5), (4.0, 5.0)]
        );
    }

    #[test]
    fn bounds_ignore_unselected_nonfinite_columns() {
        let v = vec![1.0, NAN, 2.0, NAN];
        assert_eq!(finite_bounds(&v, 2, &[0]).unwrap(), vec![(1.0, 2.0)]);
    }

    #[test]
    fn bounds_constant_column() {
        let v = rows(&[(4.0, 1.0), (4.0, 2.0)]);
        assert_eq!(finite_bounds(&v, 2, &[0]).unwrap(), vec![(4.0, 4.0)]);
    }

    #[test]
    fn bounds_of_all_nan_column_are_nan() {
        let v = rows(&[(NAN, 1.0)]);
        let b = finite_bounds(&v, 2, &[0]).unwrap();
        assert!(b[0].0.is_nan() && b[0].1.is_nan());
    }

    #[test]
    fn huge_and_tiny_magnitudes_preserved() {
        let v = rows(&[(1e-300, -1e300), (f64::MAX, f64::MIN_POSITIVE)]);
        assert_eq!(
            finite_bounds(&v, 2, &[0, 1]).unwrap(),
            vec![(1e-300, f64::MAX), (-1e300, f64::MIN_POSITIVE)]
        );
    }

    // ---- clip_segments: gap fixture segments [0,8) and [11,21) in one trajectory (rows 0..21)
    fn clip(lo: i64, hi: i64) -> Vec<(i64, i64)> {
        let c = clip_segments(&[0, 11], &[8, 21], &[0, 0], &[lo], &[hi]).unwrap();
        c.start.iter().zip(&c.stop).map(|(&a, &b)| (a, b)).collect()
    }

    #[test]
    fn clip_up_to_and_including_cursor_row() {
        assert_eq!(clip(0, 16), vec![(0, 8), (11, 16)]); // cursor row 15
        assert_eq!(clip(0, 21), vec![(0, 8), (11, 21)]); // cursor on last row: everything
    }

    #[test]
    fn clip_with_cursor_inside_gap_stops_at_gap() {
        assert_eq!(clip(0, 10), vec![(0, 8)]); // cursor row 9 is NaN
    }

    #[test]
    fn clip_before_first_sample_is_empty() {
        assert_eq!(clip(0, 0), vec![]);
    }

    #[test]
    fn clip_cursor_on_first_sample_gives_singleton() {
        assert_eq!(clip(0, 1), vec![(0, 1)]);
        assert_eq!(clip(0, 12), vec![(0, 8), (11, 12)]);
    }

    #[test]
    fn clip_trail_window_drops_and_shortens_from_the_left() {
        assert_eq!(clip(5, 16), vec![(5, 8), (11, 16)]);
        assert_eq!(clip(9, 16), vec![(11, 16)]);
        assert_eq!(clip(14, 16), vec![(14, 16)]);
    }

    #[test]
    fn clip_applies_each_trajectorys_own_window() {
        // traj 0 rows [0,3), traj 1 rows [3,7) with a gap at row 5: segments [3,5), [6,7)
        let c = clip_segments(&[0, 3, 6], &[3, 5, 7], &[0, 1, 1], &[0, 3], &[2, 7]).unwrap();
        assert_eq!(c.start, vec![0, 3, 6]);
        assert_eq!(c.stop, vec![2, 5, 7]);
        assert_eq!(c.trajectory, vec![0, 1, 1]);
        let c = clip_segments(&[0, 3, 6], &[3, 5, 7], &[0, 1, 1], &[0, 3], &[3, 3]).unwrap();
        assert_eq!((c.start, c.stop, c.trajectory), (vec![0], vec![3], vec![0]));
    }

    #[test]
    fn clip_rejects_inconsistent_inputs() {
        assert_eq!(
            clip_segments(&[0], &[1, 2], &[0], &[0], &[1]),
            Err(GeometryError::Shape)
        );
        assert_eq!(
            clip_segments(&[0], &[1], &[3], &[0], &[1]),
            Err(GeometryError::Shape)
        );
    }

    proptest::proptest! {
        /// Clipping equals intersecting the drawable-row mask with the window, row by row.
        #[test]
        fn clip_matches_row_mask(
            mask in proptest::collection::vec(proptest::bool::weighted(0.75), 1..200),
            a in 0usize..200,
            b in 0usize..200,
        ) {
            let n = mask.len();
            let v: Vec<f64> = mask.iter().flat_map(|&ok| [if ok { 1.0 } else { NAN }, 0.0]).collect();
            let s = segments(&v, 2, &[0, n as i64], &[0, 1]).unwrap();
            let (lo, hi) = ((a % (n + 1)) as i64, (b % (n + 1)) as i64);
            let c = clip_segments(&s.start, &s.stop, &s.trajectory, &[lo], &[hi]).unwrap();
            let mut covered = vec![false; n];
            for (&x, &y) in c.start.iter().zip(&c.stop) {
                proptest::prop_assert!(x < y);
                for r in x..y { covered[r as usize] = true; }
            }
            let want: Vec<bool> = (0..n).map(|r| mask[r] && (r as i64) >= lo && (r as i64) < hi).collect();
            proptest::prop_assert_eq!(covered, want);
        }
    }

    proptest::proptest! {
        /// Invariant: segments cover exactly the drawable samples, never overlap, stay in order
        /// and inside their trajectory.
        #[test]
        fn segments_cover_exactly_the_drawable_samples(
            mask in proptest::collection::vec(proptest::bool::weighted(0.8), 1..300),
            cut in proptest::collection::btree_set(1usize..300, 0..5),
        ) {
            let n = mask.len();
            let v: Vec<f64> = mask.iter().enumerate()
                .flat_map(|(i, &ok)| [if ok { i as f64 } else { NAN }, 0.0])
                .collect();
            let mut offsets = vec![0i64];
            offsets.extend(cut.iter().filter(|&&c| c < n).map(|&c| c as i64));
            offsets.push(n as i64);
            let s = segments(&v, 2, &offsets, &[0, 1]).unwrap();
            let mut covered = vec![false; n];
            let mut last_stop = 0i64;
            for i in 0..s.start.len() {
                let (j, a, b) = (s.trajectory[i] as usize, s.start[i], s.stop[i]);
                proptest::prop_assert!(a < b && a >= last_stop);
                proptest::prop_assert!(a >= offsets[j] && b <= offsets[j + 1]);
                for r in a..b { covered[r as usize] = true; }
                last_stop = b;
            }
            proptest::prop_assert_eq!(covered, mask.clone());
            let nan_total: i64 = s.nan_samples.iter().sum();
            proptest::prop_assert_eq!(nan_total as usize, mask.iter().filter(|m| !**m).count());
        }
    }
}

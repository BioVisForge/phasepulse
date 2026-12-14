//! Time cursor: which samples exist at a given physical time.
//!
//! For a physical time `tau` and each trajectory, the cursor is the local index of the **last
//! sample with `t <= tau`** (exact comparison, no tolerance), or `-1` when `tau` precedes the
//! trajectory's first sample. It holds at the last sample after the trajectory ends. It never
//! interpolates: `tau` between two samples selects the earlier one.
//!
//! Precondition: `time` was validated by [`crate::trajectory::validate_time`] (finite, strictly
//! increasing per trajectory); offsets are re-checked here because they index memory.

use crate::trajectory::{ranges, validate_offsets};

/// Invalid cursor request.
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum CursorError {
    /// `offsets` do not partition `time` into non-empty trajectories.
    BadOffsets,
    /// `taus[index]` is NaN or infinite.
    NonFiniteTime {
        /// Position of the offending time in `taus`.
        index: usize,
        /// The offending value.
        value: f64,
    },
}

/// Cursor for every `(tau, trajectory)` pair, row-major `[taus.len(), n_trajectories]`.
///
/// `tau` is a **physical** time (same units as `time`), not a frame index or video second. Each entry
/// is the local index of the last sample with `t <= tau` (exact comparison, no tolerance), or `-1` if
/// `tau` precedes that trajectory's first sample. After a trajectory ends, the cursor stays on its last
/// sample. A time between two samples selects the earlier one: **nothing is interpolated**. `taus` may
/// be in any order. Requires `time` already validated by [`crate::trajectory::validate_time`]. Cost is
/// one binary search per pair.
///
/// Only time is read, not state values: a sample whose states are NaN/±inf (a gap) still counts, so
/// the cursor can land on a gap row. [`crate::geometry::clip_segments`] then ends the drawn path at
/// the last drawable sample before it.
///
/// # Errors
/// [`CursorError::BadOffsets`] for invalid offsets; [`CursorError::NonFiniteTime`] for a NaN/±inf
/// `tau`.
///
/// ```
/// use _rust::temporal::time_cursor;
/// let time = [0.0, 0.1, 0.25, 2.0];
/// let cursor = time_cursor(&time, &[0, 4], &[-1.0, 0.1, 1.0, 9.0]).unwrap();
/// assert_eq!(cursor, vec![-1, 1, 2, 3]);
/// ```
pub fn time_cursor(time: &[f64], offsets: &[i64], taus: &[f64]) -> Result<Vec<i64>, CursorError> {
    validate_offsets(offsets, time.len()).map_err(|_| CursorError::BadOffsets)?;
    if let Some((index, &value)) = taus.iter().enumerate().find(|(_, t)| !t.is_finite()) {
        return Err(CursorError::NonFiniteTime { index, value });
    }
    let n_traj = offsets.len() - 1;
    let mut out = Vec::with_capacity(taus.len() * n_traj);
    for &tau in taus {
        for (_, start, stop) in ranges(offsets) {
            // Number of samples with t <= tau; time is strictly increasing within the trajectory.
            let count = time[start..stop].partition_point(|&t| t <= tau);
            out.push(count as i64 - 1);
        }
    }
    Ok(out)
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Largest f64 strictly below `x` (x finite, nonzero handled for the values used here).
    fn below(x: f64) -> f64 {
        if x > 0.0 {
            f64::from_bits(x.to_bits() - 1)
        } else if x < 0.0 {
            f64::from_bits(x.to_bits() + 1)
        } else {
            -f64::from_bits(1)
        }
    }

    fn above(x: f64) -> f64 {
        -below(-x)
    }

    // Irregular single trajectory: t = 0.0, 0.1, 0.25, 2.0
    const T1: [f64; 4] = [0.0, 0.1, 0.25, 2.0];

    fn cur1(tau: f64) -> i64 {
        time_cursor(&T1, &[0, 4], &[tau]).unwrap()[0]
    }

    #[test]
    fn before_first_sample_is_minus_one() {
        assert_eq!(cur1(-5.0), -1);
        assert_eq!(cur1(below(0.0)), -1);
    }

    #[test]
    fn exactly_at_first_sample_includes_it() {
        assert_eq!(cur1(0.0), 0);
    }

    #[test]
    fn between_samples_holds_the_earlier_one() {
        assert_eq!(cur1(0.05), 0);
        assert_eq!(cur1(below(0.1)), 0);
        assert_eq!(cur1(1.0), 2);
    }

    #[test]
    fn exactly_at_interior_sample_includes_it() {
        assert_eq!(cur1(0.1), 1);
        assert_eq!(cur1(0.25), 2);
        assert_eq!(cur1(above(0.25)), 2);
    }

    #[test]
    fn exactly_at_and_after_last_sample() {
        assert_eq!(cur1(below(2.0)), 2);
        assert_eq!(cur1(2.0), 3);
        assert_eq!(cur1(above(2.0)), 3);
        assert_eq!(cur1(1e300), 3);
    }

    #[test]
    fn ragged_trajectories_with_disjoint_time_ranges() {
        // a: 0, 1, 2   b: 10, 10.5   c: 1.5 (single sample)
        let time = [0.0, 1.0, 2.0, 10.0, 10.5, 1.5];
        let offsets = [0, 3, 5, 6];
        let taus = [-1.0, 1.5, 2.0, 10.25, 11.0];
        let got = time_cursor(&time, &offsets, &taus).unwrap();
        #[rustfmt::skip]
        let want = vec![
            -1, -1, -1,  // tau = -1
             1, -1,  0,  // tau = 1.5 (c exactly at its only sample)
             2, -1,  0,  // tau = 2
             2,  0,  0,  // tau = 10.25
             2,  1,  0,  // tau = 11
        ];
        assert_eq!(got, want);
    }

    #[test]
    fn taus_need_not_be_sorted() {
        let got = time_cursor(&T1, &[0, 4], &[2.0, 0.0, 0.1]).unwrap();
        assert_eq!(got, vec![3, 0, 1]);
    }

    #[test]
    fn near_identical_and_extreme_times() {
        let a = 1e-300;
        let time = [a, above(a), 1e300];
        assert_eq!(time_cursor(&time, &[0, 3], &[a]).unwrap(), vec![0]);
        assert_eq!(time_cursor(&time, &[0, 3], &[above(a)]).unwrap(), vec![1]);
        assert_eq!(
            time_cursor(&time, &[0, 3], &[below(1e300)]).unwrap(),
            vec![1]
        );
        let neg = [-3.0, -2.0, -1.0];
        assert_eq!(time_cursor(&neg, &[0, 3], &[-2.5]).unwrap(), vec![0]);
    }

    #[test]
    fn empty_taus_give_empty_result() {
        assert_eq!(time_cursor(&T1, &[0, 4], &[]).unwrap(), Vec::<i64>::new());
    }

    #[test]
    fn rejects_non_finite_tau() {
        match time_cursor(&T1, &[0, 4], &[0.0, f64::NAN]) {
            Err(CursorError::NonFiniteTime { index, value }) => {
                assert_eq!(index, 1);
                assert!(value.is_nan());
            }
            other => panic!("expected NonFiniteTime, got {other:?}"),
        }
        assert!(matches!(
            time_cursor(&T1, &[0, 4], &[f64::INFINITY]),
            Err(CursorError::NonFiniteTime { index: 0, .. })
        ));
    }

    #[test]
    fn rejects_bad_offsets() {
        assert_eq!(
            time_cursor(&T1, &[0, 3], &[0.0]),
            Err(CursorError::BadOffsets)
        );
        assert_eq!(
            time_cursor(&T1, &[0, 0, 4], &[0.0]),
            Err(CursorError::BadOffsets)
        );
    }

    proptest::proptest! {
        /// Binary search agrees with a naive linear scan on random ragged, irregular data.
        #[test]
        fn matches_linear_scan(
            steps in proptest::collection::vec(1e-9f64..10.0, 1..120),
            cuts in proptest::collection::btree_set(1usize..120, 0..4),
            starts in proptest::collection::vec(-50.0f64..50.0, 5),
            taus in proptest::collection::vec(-100.0f64..700.0, 0..40),
        ) {
            let n = steps.len();
            let mut offsets = vec![0i64];
            offsets.extend(cuts.iter().filter(|&&c| c < n).map(|&c| c as i64));
            offsets.push(n as i64);
            let mut time = vec![0.0; n];
            for (j, w) in offsets.windows(2).enumerate() {
                let mut t = starts[j % starts.len()];
                for i in w[0] as usize..w[1] as usize { t += steps[i]; time[i] = t; }
            }
            // Also probe exactly at sample times.
            let mut probes = taus.clone();
            probes.extend(time.iter().step_by(7));
            let got = time_cursor(&time, &offsets, &probes).unwrap();
            let nt = offsets.len() - 1;
            for (f, &tau) in probes.iter().enumerate() {
                for j in 0..nt {
                    let (a, b) = (offsets[j] as usize, offsets[j + 1] as usize);
                    let naive = (a..b).filter(|&i| time[i] <= tau).count() as i64 - 1;
                    proptest::prop_assert_eq!(got[f * nt + j], naive);
                }
            }
        }
    }
}

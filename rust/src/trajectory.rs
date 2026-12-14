//! Trajectory layout and time validation.
//!
//! Layout: all trajectories are concatenated. Trajectory `j` owns global rows
//! `offsets[j]..offsets[j + 1]`. Samples are never reordered.

/// Why a time array was rejected.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum TimeErrorKind {
    /// A time value is NaN or infinite.
    NonFinite,
    /// A time value is not strictly greater than its predecessor in the same trajectory.
    NotIncreasing,
    /// The offsets array does not describe a valid partition of the samples.
    BadOffsets,
}

/// First violation found while validating time.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct TimeError {
    /// Which rule was violated.
    pub kind: TimeErrorKind,
    /// Trajectory index (for `BadOffsets`: index into `offsets`).
    pub trajectory: usize,
    /// Global sample (row) index of the offending value.
    pub sample: usize,
    /// Previous time in the same trajectory (NaN when not applicable).
    pub previous: f64,
    /// Offending time value (NaN when not applicable).
    pub value: f64,
}

/// Check that `offsets` partitions `n_samples` rows into non-empty trajectories.
///
/// `offsets` must start at 0, increase strictly (no empty trajectory) and end at `n_samples`.
///
/// Both inputs are row counts and row indices: they carry no units or time, and being integers they
/// cannot be NaN or ±inf. No sample values are read, so gaps are not inspected here, and nothing is
/// interpolated.
///
/// # Errors
/// [`TimeErrorKind::BadOffsets`], with `trajectory` set to the offending index into `offsets`.
///
/// ```
/// use _rust::trajectory::validate_offsets;
/// assert!(validate_offsets(&[0, 3, 5], 5).is_ok());
/// assert!(validate_offsets(&[0, 0, 5], 5).is_err()); // empty trajectory
/// ```
pub fn validate_offsets(offsets: &[i64], n_samples: usize) -> Result<(), TimeError> {
    let bad = |index: usize| TimeError {
        kind: TimeErrorKind::BadOffsets,
        trajectory: index,
        sample: 0,
        previous: f64::NAN,
        value: f64::NAN,
    };
    if offsets.len() < 2 || offsets[0] != 0 {
        return Err(bad(0));
    }
    for (j, pair) in offsets.windows(2).enumerate() {
        if pair[1] <= pair[0] {
            return Err(bad(j + 1));
        }
    }
    if usize::try_from(offsets[offsets.len() - 1]).ok() != Some(n_samples) {
        return Err(bad(offsets.len() - 1));
    }
    Ok(())
}

/// Iterate `(trajectory, start, stop)` global row ranges of already validated `offsets`.
///
/// Rows are returned in input order; nothing is sorted or merged.
///
/// `offsets` holds row indices (no units or time; integers, so no NaN or ±inf). No sample values are
/// read, so gaps play no part, and nothing is interpolated.
///
/// # Errors
/// None are returned: call [`validate_offsets`] first. Fewer than two offsets yield nothing; other
/// invalid offsets yield meaningless ranges.
pub fn ranges(offsets: &[i64]) -> impl Iterator<Item = (usize, usize, usize)> + '_ {
    offsets
        .windows(2)
        .enumerate()
        .map(|(j, pair)| (j, pair[0] as usize, pair[1] as usize))
}

/// Validate that time is finite and **strictly increasing within every trajectory**.
///
/// `time` holds the physical (model or measurement) time of each sample, in the user's units, which
/// are not interpreted here. Layout: trajectories are concatenated; trajectory `j` owns global rows
/// `offsets[j]..offsets[j + 1]` (validated by [`crate::trajectory::validate_offsets`]). Trajectories are independent: their time ranges may overlap or
/// differ, and their spacing may be irregular. Nothing is sorted, deduplicated or interpolated: the
/// first violation is reported, and the caller turns it into an error message.
///
/// # Errors
/// The first [`TimeError`] in row order: [`TimeErrorKind::NonFinite`] for NaN/±inf time,
/// [`TimeErrorKind::NotIncreasing`] for a duplicate or decreasing time, or
/// [`TimeErrorKind::BadOffsets`].
///
/// ```
/// use _rust::trajectory::{validate_time, TimeErrorKind};
/// assert!(validate_time(&[0.0, 0.5, 3.0, 0.0, 1.0], &[0, 3, 5]).is_ok()); // two trajectories
/// let err = validate_time(&[0.0, 1.0, 1.0], &[0, 3]).unwrap_err();
/// assert_eq!((err.kind, err.sample), (TimeErrorKind::NotIncreasing, 2));
/// ```
pub fn validate_time(time: &[f64], offsets: &[i64]) -> Result<(), TimeError> {
    validate_offsets(offsets, time.len())?;
    for (trajectory, start, stop) in ranges(offsets) {
        let mut previous = f64::NAN;
        for (sample, &value) in time.iter().enumerate().take(stop).skip(start) {
            if !value.is_finite() {
                return Err(TimeError {
                    kind: TimeErrorKind::NonFinite,
                    trajectory,
                    sample,
                    previous,
                    value,
                });
            }
            // `previous` is NaN for the first sample, and NaN comparisons are false.
            if value <= previous {
                return Err(TimeError {
                    kind: TimeErrorKind::NotIncreasing,
                    trajectory,
                    sample,
                    previous,
                    value,
                });
            }
            previous = value;
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn kind(time: &[f64], offsets: &[i64]) -> Option<(TimeErrorKind, usize, usize)> {
        validate_time(time, offsets)
            .err()
            .map(|e| (e.kind, e.trajectory, e.sample))
    }

    #[test]
    fn accepts_increasing() {
        assert_eq!(kind(&[0.0, 1.0, 2.0], &[0, 3]), None);
    }

    #[test]
    fn accepts_irregular_spacing() {
        assert_eq!(kind(&[0.0, 1e-12, 3.5, 1e6], &[0, 4]), None);
    }

    #[test]
    fn accepts_single_sample() {
        assert_eq!(kind(&[7.0], &[0, 1]), None);
    }

    #[test]
    fn rejects_duplicate_time() {
        let err = validate_time(&[0.0, 1.0, 1.0], &[0, 3]).unwrap_err();
        assert_eq!(err.kind, TimeErrorKind::NotIncreasing);
        assert_eq!((err.trajectory, err.sample), (0, 2));
        assert_eq!((err.previous, err.value), (1.0, 1.0));
    }

    #[test]
    fn rejects_decreasing_time_in_second_trajectory() {
        let err = validate_time(&[0.0, 1.0, 5.0, 4.0], &[0, 2, 4]).unwrap_err();
        assert_eq!(err.kind, TimeErrorKind::NotIncreasing);
        assert_eq!((err.trajectory, err.sample), (1, 3));
        assert_eq!((err.previous, err.value), (5.0, 4.0));
    }

    #[test]
    fn rejects_nan_time() {
        assert_eq!(
            kind(&[0.0, f64::NAN, 2.0], &[0, 3]),
            Some((TimeErrorKind::NonFinite, 0, 1))
        );
    }

    #[test]
    fn rejects_inf_time() {
        assert_eq!(
            kind(&[f64::NEG_INFINITY, 0.0], &[0, 2]),
            Some((TimeErrorKind::NonFinite, 0, 0))
        );
        assert_eq!(
            kind(&[0.0, f64::INFINITY], &[0, 2]),
            Some((TimeErrorKind::NonFinite, 0, 1))
        );
    }

    #[test]
    fn independent_trajectories_may_overlap_in_time() {
        assert_eq!(kind(&[0.0, 1.0, 2.0, 0.0, 1.0], &[0, 3, 5]), None);
    }

    #[test]
    fn rejects_bad_offsets() {
        // does not start at zero
        assert_eq!(
            kind(&[0.0, 1.0], &[1, 2]).map(|k| k.0),
            Some(TimeErrorKind::BadOffsets)
        );
        // last offset != number of samples
        assert_eq!(
            kind(&[0.0, 1.0], &[0, 1]).map(|k| k.0),
            Some(TimeErrorKind::BadOffsets)
        );
        // empty trajectory
        assert_eq!(
            kind(&[0.0, 1.0], &[0, 0, 2]).map(|k| k.0),
            Some(TimeErrorKind::BadOffsets)
        );
        // decreasing offsets
        assert_eq!(
            kind(&[0.0, 1.0, 2.0], &[0, 2, 1, 3]).map(|k| k.0),
            Some(TimeErrorKind::BadOffsets)
        );
        // no trajectory at all
        assert_eq!(
            kind(&[], &[0]).map(|k| k.0),
            Some(TimeErrorKind::BadOffsets)
        );
    }

    proptest::proptest! {
        #[test]
        fn strictly_increasing_sequences_always_pass(
            steps in proptest::collection::vec(1e-9f64..1e3, 1..200),
            start in -1e6f64..1e6,
        ) {
            let mut t = start;
            let time: Vec<f64> = steps.iter().map(|s| { t += s; t }).collect();
            let offsets = [0, time.len() as i64];
            proptest::prop_assert!(validate_time(&time, &offsets).is_ok());
        }

        #[test]
        fn swapping_two_distinct_neighbours_is_always_rejected(
            steps in proptest::collection::vec(1e-6f64..1e3, 2..100),
            pick in 0usize..1000,
        ) {
            let mut t = 0.0;
            let mut time: Vec<f64> = steps.iter().map(|s| { t += s; t }).collect();
            let i = pick % (time.len() - 1);
            time.swap(i, i + 1);
            let offsets = [0, time.len() as i64];
            let err = validate_time(&time, &offsets).unwrap_err();
            proptest::prop_assert_eq!(err.kind, TimeErrorKind::NotIncreasing);
            proptest::prop_assert_eq!(err.sample, i + 1);
        }
    }
}

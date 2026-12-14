# Post-PhasePulse BioVisForge maintenance policy (draft)

After a verified PhasePulse release, the intended suite is **MatriPulse, TopoPulse, PhasePulse**. This task does not authorize new repositories or features unrelated to those tools.

Priorities: maintain current Python/Rust compatibility; test reproducibility; security fixes; scientific correction notices; performance regression detection; documentation, UX and installation friction; compatibility between the three packages. Use versioned releases with changelogs and actual CI evidence.

Define supported Python ranges based on actual wheel availability and upstream libraries; test OS platforms for which binaries are published. Keep a small suite compatibility matrix and a reproducible suite demo. Public sites/documentation must show real releases only.

Feature requests are accepted when they improve these three engines; speculative new visualization products are outside this project's scope.

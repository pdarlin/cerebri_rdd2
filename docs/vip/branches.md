# Branch and commit guide

Inventory: 17 December 2026. Links pin the audited firmware, not later documentation
commits. No existing branch is renamed or removed.

| Branch / reference | Audited commit | Purpose and relationship | Recommended use |
| --- | --- | --- | --- |
| `main` (remote before cleanup) | [`4b0bd5bb6c9d32e5964f98056fdcc2a40cbad3a5`](https://github.com/pdarlin/cerebri_rdd2/tree/4b0bd5bb6c9d32e5964f98056fdcc2a40cbad3a5) | Existing integration history, original GPIO marker, Zhi Lin's opt-in SystemView instrumentation, Ari's final scope report. Already instrumented before cleanup. | Project navigation and existing SystemView procedures; no new experimental firmware is merged into it. |
| `gpio_latency` | [`5d8f389afef56e262ecda582efc723ed92728e31`](https://github.com/pdarlin/cerebri_rdd2/tree/5d8f389afef56e262ecda582efc723ed92728e31) | Same pre-marker source as the original local `main`. Despite its name, this branch has no added GPIO latency instrumentation. | Clean source baseline; explicitly pin this revision. |
| Historical original marker | [`9febcd5e28d496ceebc9ec0feee80ddd6fbf31b4`](https://github.com/pdarlin/cerebri_rdd2/tree/9febcd5e28d496ceebc9ec0feee80ddd6fbf31b4) | Pierson's child of `5d8f389`; CH1 continues through output and `finalize_cycle()`. Ancestor of both `main` and v2. | Reproduce legacy marker and SystemView baseline source (plus separately recorded Zephyr fix). |
| `gpio-timing-v2` | [`dc97bd462498d3cb18b00986079eb6817bdce125`](https://github.com/pdarlin/cerebri_rdd2/tree/dc97bd462498d3cb18b00986079eb6817bdce125) | Pierson's child of `9febcd5`; CH1 ends before output; CH2 measures accepted driver acquisition. Diverges from SystemView development on `main`. | Two-channel GPIO investigation and proposed matched-control-rate experiment. |
| `docs/final-oscilloscope-comparison` | [`8c78f97c3b29e3241043a8565e22a90ab5feee25`](https://github.com/pdarlin/cerebri_rdd2/tree/8c78f97c3b29e3241043a8565e22a90ab5feee25) | Ari's verified continuous scope report on the SystemView history; merged into pre-cleanup `main`. | Immutable measurement report and figures. |
| `docs/fall-2026-navigation` | New documentation branch based on `4b0bd5b` | Documentation only; also applied to the default branch and v2 without moving firmware files. | Winter/Spring starting guide. |

The original local `main` was eight commits behind the remote. Its old tip and
every pre-fetch local/remote branch have local safety references under
`refs/backups/fall-2026-20261217/`. These references are local and are not pushed.
The pre-existing agent checkpoint was also referenced; it is session metadata,
not experiment provenance.

Authorship is read from Git: Pierson (`pdarlin`) wrote the GPIO markers; Zhi Lin
(`ZhiJames`, `shaoxiailin@gmail.com`) added SystemView work in `10aaff9`, `4d24ae5`,
`e0cdb99`, `1b4b97a`; Ari Grein wrote `6711cff` and `8c78f97`. The baseline and
upstream drivers retain their original authors. A commit author is not proof of
who operated an oscilloscope or generated an unlabelled capture.

For Spring 2027, create a new experiment branch from v2 for GPIO changes. For
SystemView development, create one from the preserved `main` history. Do not merge
the two instrumentation systems without reviewing their different acquisition
hooks and driver patch strategies. Keep the clean `5d8f389` baseline accessible.

# KAIROS cycle adaptation

Source reviewed: the user-supplied `kairos-main.zip`, including `core.py`,
`readme.md`, `detect.py`, and `test_smoke.py`.

The source defines a GmG cycle as a tuple containing period, phase offset,
leading/trailing Gaussian parameters and amplitude. It maps global time to
cycle-local time using a modulo operation, repeats the declared cycle over
multiple periods, and combines a stack of cycles. Its detector then evaluates
a residual against the combined cyclical baseline.

The instructional engine adapts only the architecture of that cycle model:

| KAIROS concept | Instructional adaptation |
|---|---|
| Declared cycle | A criterion-specific learning/questioning episode |
| Phase offset and local phase | Explicit learning phase followed by questioning phase |
| Periodic repetition | Start a new numbered episode after a failed or insufficient episode |
| Cycle stack | Nine criterion-specific evidence streams |
| Combined cycle evaluation | Aggregate decision across all nine criteria |

The adaptation intentionally omits physical time, numeric periods, Gaussian
envelopes, Bayesian signal/noise thresholds, residual analysis, anomaly
amplitude, QAE, REST/WebSocket services, and KAIROS's NumPy/SciPy/Qiskit
requirements. Those are specific to its time-series detection domain.

The teaching cycle is event-driven. A learner progresses by completing
instruction and demonstrating evidence, not by waiting for a calendar interval.

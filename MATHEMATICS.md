# Mathematical and evidence specification — 0.2.0

## 1. Two nested cycles

Let an episode cycle be \(E_{d,c,k}\), where:
- \(d\) is one of three domains;
- \(c\) is one of the three criteria in that domain;
- \(k\) is the episode-cycle number for that criterion.

Each episode has two ordered phases:

\[
E_{d,c,k}: \quad L \rightarrow Q \rightarrow R
\]

where \(L\) is learning, \(Q\) is questioning, and \(R\) is the evidence result. The transition \(L\rightarrow Q\) requires at least one recorded learning-evidence item. Question responses cannot be recorded before that transition.

For question item \(i\), let \(x_i\in\{0,1\}\) denote correctness and \(u_i\) indicate assisted or open-book work. Only independent, closed-book evidence is eligible:

\[
I_k=\{i:u_i=0\}, \qquad
s_k=\frac{\sum_{i\in I_k}x_i}{|I_k|}.
\]

The default episode gate is:

\[
|I_k|\geq 5 \quad\land\quad s_k\geq 0.80.
\]

If the gate fails, no completed episode result is emitted. A new episode cycle is started; the failed attempt remains part of the learning history but cannot be inserted into the aggregate as a passing result.

## 2. Aggregate cycle: nine independent gates

The aggregate set contains nine criteria:

\[
\mathcal{D}=
\{\text{understanding},\text{execution},\text{transfer}\}
\times
\{1,2,3\}.
\]

For each criterion \(j\), let \(R_j\) be its completed episode results. Let \(K_j\) be the number of distinct episode IDs and \(U_j\) the set of unique independent question item IDs. Define:

\[
S_j=\frac{\sum_{r\in R_j}\text{correct}(r)}
{\sum_{r\in R_j}\text{evidence}(r)}.
\]

The default criterion gate is:

\[
M_j=
\mathbf{1}\left[
K_j\geq 2
\land |U_j|\geq 10
\land S_j\geq 0.90
\right].
\]

The aggregate is mastered only if every gate passes:

\[
M_{\mathrm{aggregate}}=\prod_{j=1}^{9}M_j.
\]

This is deliberately non-compensatory. A high score in recall cannot offset a failure in transfer or execution. Calendar dates do not appear in these equations.

Question item IDs must be unique within a criterion across the aggregate. Reusing an item does not create independent evidence. The code also excludes hints and open-book answers from the evidence set.

## 3. KAIROS structural adaptation

The supplied KAIROS implementation defines a cycle using a period \(T\), phase offset \(\varphi_0\), and cycle-local coordinate:

\[
\psi(t)=\left(\left(\frac{t-\varphi_0}{T}+\frac12\right)\bmod 1-\frac12\right)T.
\]

It wraps the cycle over repeated periods and aggregates a declared stack of cycles. In this package, the useful abstraction is the explicit separation between a local repeating cycle and a higher-level aggregate of multiple cycles.

The pedagogical adaptation does **not** use KAIROS's physical-time Gaussian cycle, Bayesian signal/noise threshold, residual norm, anomaly amplitude or quantum amplitude estimation. Learning cycles are event-driven and advance on recorded instructional and assessment events, not elapsed clock time. The nine criteria form the aggregate stack; each criterion accumulates its own completed episode cycles.

## 4. Interpretation

The defaults (five items, 80% episode threshold, two episode cycles, ten unique items, 90% aggregate threshold) are explicit engineering policy choices. They are configurable and should be validated against the task, learner population and consequences of false mastery decisions. They are not claimed as constants established by cognitive science.

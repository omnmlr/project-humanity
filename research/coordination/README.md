# Project Humanity coordination experiment: reproducible evidence, not a production claim

## Run
From this directory, with Node.js 18 or later and no dependencies:
```
node coordination.cjs --test
node coordination.cjs --trials 128
node coordination.cjs --trials 128 --json
node coordination.cjs --trials 128 --seed-offset 2000 --json
```
Source: [`coordination.cjs`](coordination.cjs). The implementation and tests ran on Node.js 24. 10 invariant/test groups passed: repeatability, dependency order and availability, no self-review, approval threshold and identity, weight bound, lease duplicate avoidance, retraction path, no oracle no-op, no-review gates, and stress/summaries (10 is an informal suite label, not framework-counted individual asserts). Two non-overlapping sets of 128 seeds, 11 scenarios x 6 policies each = 16,896 simulated policy-world trajectories across those comparison runs. Each 128-seed world set uses seeded world/scheduling event hash keys; policies use identical latent initial world/availability keyed by person/time; attempts not present in both schedules have no corresponding observation, and assignment/admission differences can change which sample is used. 95% intervals are approximate paired Monte Carlo intervals, conditional on the synthetic generator, not uncertainty for communities or multiplicity-adjusted confirmatory testing. No inference from all-zero endpoints.

## Methods
Synthetic DAG defaults: 48 tasks, up to 3 parents, 24 participants, including 6 dedicated reviewers, 68 abstract calendar ticks, tasks at depth 6 weighted 4, others weighted 1; worker's personal role affects duration and quality; some workers are phone-limited and can access two task classes. Availability pauses work, severe dropout abandons work. Review errors include biased reviewers and latent shared blind spots. Acceptance of a bad ancestor makes dependent work wrong in this intentionally strict model. Baselines: volunteer-selected issues with FIFO reviewer + duplicate claims; same with an exclusive claim; capability-informed direct posting with no gate; capability-informed exclusive claim + FIFO single review. Candidates: capability/critical-path matching, risk-dependent distinct method-group review plus pressure-aware ranking, with/without external deterministic audit and dependent-state retraction. This does not isolate the incremental effect of any one factor within the risk bundle. Dedicated review staffing is fixed across policies within each scenario; direct posting cannot use that capacity for work, so report saved review costs separately. Reviewers can be idle even under apparent scarcity if no qualified different-method reviewer is available. Thresholds and weights are illustrative, not learned from real data. The scenario named sparse-calibrated is a bundle (single parent, longer horizon, better author/reviewer quality, lower correlation), not an isolating topology ablation.

## Selected main run (128 seeds)
Means are currently accepted weighted units, not total submissions or medical/scientific discoveries. Endpoint is a count per world. Source CLI JSON includes paired deltas, time, backlog, duplicate and audit metrics.
| Scenario | Policy | Correct | Wrong | Correct endpoints |
|---|---|---:|---:|---:|
| Balanced | Issue + FIFO | 11.344 | 11.258 | 0 |
| Balanced | Issue + exclusive claim + FIFO | 10.117 | 9.875 | 0 |
| Balanced | Capability + direct post | 6.281 | 65.688 | 0 |
| Balanced | Capability + FIFO | 11.086 | 9.641 | 0 |
| Balanced | Risk gate | 12.313 | 4.828 | 0 |
| Balanced | Risk gate + deterministic audits | 13.609 | 2.609 | 0 |
| Review-scarce | Capability + FIFO | 9.914 | 7.398 | 0 |
| Review-scarce | Risk gate | 6.672 | 2.227 | 0 |
| Review-scarce | Risk gate + audits | 6.984 | 1.227 | 0 |
| Shared blind spots | Capability + FIFO | 5.563 | 18.180 | 0 |
| Shared blind spots | Risk gate | 6.281 | 11.914 | 0 |
| Shared blind spots | Risk gate + audits | 8.203 | 5.180 | 0 |
| Sparse-calibrated | Issue + FIFO | 51.867 | 9.328 | 4.961 |
| Sparse-calibrated | Capability + FIFO | 50.406 | 8.680 | 4.516 |
| Sparse-calibrated | Risk gate | 49.688 | 3.781 | 4.188 |
| Sparse-calibrated | Risk gate + audits | 53.484 | 1.727 | 4.695 |

Balanced risk vs capability-FIFO: wrong delta -4.812 [-5.594,-4.031], correct +1.227 [0.318,2.135]. Alternate seeds: wrong -4.258 [-4.915,-3.600], correct +1.164 [0.417,1.911].
Scarce risk vs capability-FIFO: wrong -5.172 [-5.926,-4.418], correct -3.242 [-3.957,-2.527]; alternate -5.484 [-6.233,-4.735], -3.500 [-4.280,-2.720]. Review slots that satisfy independence matter in addition to count.
Balanced audit vs capability-FIFO: wrong delta -7.031 [-7.798,-6.264], correct +2.523 [1.624,3.422]. Alternate seeds -6.812 [-7.547,-6.078], +2.734 [2.031,3.438]. Audit configured on 42% of tasks, averages 8.094 audit events costing 16.578 dedicated-reviewer ticks. No external tests => audit lane has no effect. The deterministic test's perfection is a deliberately strong assumption only relevant to an unambiguous acceptance criterion; never apply this conclusion to subjective/scientific truth by analogy.
Sparse calibrated audit vs capability-FIFO endpoint difference +0.180 [-0.220,0.580]; alternate +0.016 [-0.345,0.376]. No established endpoint gain. More volunteers with fixed reviewer staffing did not improve capability/FIFO here (correct 11.086→10.367), nor did simple claim/skill matching beat the strongest baseline universally. Uncoordinated duplicate attempts sometimes act as a speed/quality race in this model, although they consume contributor time. Separate undesired collisions from planned replication, and impose realistic review and outcome costs. Both baseline and candidate fail to reach endpoints in the harder dense instance; select a shallow founding mission and avoid extrapolating efficacy from intermediate correct units. Revise/relax dependency poisoning assumptions after an actual pilot.

## Math and architecture consequences
- For equally accurate reviewer false-pass indicator variables with marginal q and pairwise conditional correlation rho given an incorrect result, P(both false pass) = q² + rho*q*(1-q) by the definition of covariance. At q=.20, rho=.5 gives .12 rather than .04; disclose shared sources/methods/provenance, not simply different agent names. Requiring agreement does not prove truth.
- Review pressure proxy: required reviewer-ticks arriving per window divided by actually eligible reviewer-ticks in that window. When above 1, load exceeds service before retries; add separate estimates by skill/method group, flag unresolved second-review capacity, throttle high-consequence publication, and send available participants to legitimate review/replication lanes. Never quietly relax a named high-risk gate to lift throughput.
- Simple implementation first: central maintained/provenance-linked append-only decisions (or Git ledger), pull/self-assign interface, short exclusive claim for production tasks, deliberate independently typed replication lanes, specialist review, deterministic check where defined, and dependency citation to exact immutable version. Amend via explicit retraction/supersession; never delete negative results or silently propagate stale evidence. Do not equate central publication authority with central resource ownership. A federated/hierarchical architecture should await measured scaling constraints.
- Next pilot: a safe shallow external mission with preregistered acceptance rubric, about 20–40 work packets, synthetic and real data separately, paired cohorts or crossover where learning effects are manageable, blind adjudication against seeded facts or verified references, audit-review hours counted, report accepted valid units per review-hour, independent correctness and false acceptance, repeat rate, phone completion, and endpoint utility. Compare issue-board + exclusive claims to reviewer-aware dispatch, not a no-review straw man.

## Independent sensitivity and limits

A separate reviewer reran both main and alternate seed sets and varied assumptions independently. Equalizing search/coordination overhead did not remove the headline error reduction or scarce-review throughput penalty. At 10% overhead for both policies, balanced capability-FIFO → risk produced 10.672 → 12.094 correct and 9.844 → 5.180 wrong units; under scarce review, correct units fell 10.242 → 6.547 while wrong fell 7.469 → 2.172.

**The balanced correct-throughput conclusion reverses without hard dependency-error propagation.** Keeping local correctness independent of whether an accepted ancestor is wrong gave balanced correct units 19.852 → 16.742 → 16.414 for capability-FIFO, risk, and audit, respectively; wrong units still fell 6.523 → 3.555 → 1.984. This supports testing targeted review protection, not forecasting that it raises good output universally. When modeled audit detection is 60% rather than perfect (still without false-positive audits), balanced audit gives 12.828 correct / 3.578 wrong, versus 12.313 / 4.828 for risk alone.

To reproduce the sensitivity runs, copy the source and apply one edit per copy (not cumulative). Then run `node <copy> --trials 128 --json`:

- Equal 10% overhead: replace `(p.matching?.04:.10)` with `.10`.
- Local correctness only: replace `const good=parentGood&&u` with `const good=u`.
- 60% audit detection: replace `if(!x.good)invalidate(t,now);` with `if(!x.good && u(97,t.j,w.i,now)<.6)invalidate(t,now);`.

The simulator is not the full heuristic in the design record: it uses pending proposal pressure per nominal reviewer, not adaptive lambda or measured eligible ticks. At the end, `finalPending` excludes active extraction, audits and dependency-blocked work; phone-accepted counts do not measure accessibility or time to first contribution. Audits here revise already accepted outputs; future evaluation should count time a wrong result remained accepted and the work needed to repair downstream records. Production publication of a high-consequence claim must not precede relevant evidence checks.

Primary precedents: [David P. Anderson, BOINC volunteer computing platform](https://boinc.berkeley.edu/boinc_a_platform_for_volunteer_computing.pdf#page=13), especially application-specific validators, quorum and replication costs; [Berkeley BOINC task server and locality/simulation architecture](https://boinc.berkeley.edu/boinc_papers/locality/text.php); [Gog et al., Firmament](https://www.usenix.org/conference/osdi16/technical-sessions/presentation/gog) as evidence that scheduler architecture should be tested against measured constraints, not that datacenter results transfer to humans.

## Reproducibility receipts

On Node.js 24 the exact JSON output of the two commands above had these SHA-256 digests:
- Default seeds: `cc1c3471a47660768abcf7cf74b64b2a080c48d25b7d3bc81bc2214ec421f78f`
- Offset 2000: `18021c21f057c6a6b1d6c6a0b1ae314926a2ff0ddddd3dd0b1f2a698df3ffc0f`

These are regeneration receipts, not a claim that every future Node version uses identical output formatting.

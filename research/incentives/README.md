# Incentive stress test

Reproduce from repository root with Python 3.9 or later; no dependency or network:

```sh
python3 research/incentives/experiment.py --self-test
python3 research/incentives/experiment.py --seeds 500
```

We want people to earn credit for what they verifiably did, without making access, status or pay a function of a generic impact number. This toy stress test studies what a noisy review process would do to three designs. Nothing here is a real contributor, attack target, identity system, or predicted community outcome.

## Assumptions

- Each of seeds 0–499 creates 12 synthetic actors: three phone contributors, three experts, two compute donors, two spammers and two colluding contributors. Contribution attempts total 361 per seed, with six missions; roles, frequencies and genuine-usefulness probabilities are explicit in the code. A privileged compute participant makes 58 attempts, versus typical phone/expert contributors' five to nine. "False" includes deliberate falsehood and genuinely submitted work that does not prove useful under the model; it is not synonymous with misconduct.
- Ground-truth usefulness is visible only to the simulator and never passed into scoring. Genuine usefulness is usually accepted (95%). For bad contributions, acceptance, superficial independence check and artifact verification may fail together at the system level; scenario parameters increase their joint leakage by increasing all conditional marginals. The program samples checks independently conditional on actor type/scenario; it does **not** simulate adaptive referee assignment, strategic learning or reviewer topology.
- Base → review capture → hard capture sets false spam/other acceptance at 6% → 10% → 10%, colluder acceptance 50% → 90% → 97%, deceptive independence pass at 10% → 55% → 94%, and adversarial artifact gate pass at 28% → 54% → 90%. These are hand-picked sensitivity values, not measured probabilities.
- Unique work keys are simulated; spam reuses some keys and colluders use distinct ones. A real system cannot assume keys imply distinct work or identities. Mission/role caps apply per actor; unfalsified repeat contributions can still legitimately be useful when not receiving new recognition.

## Rules and results

1. **Raw volume:** Count every attempted event. Simple to explain, aggressively favors prolific spam/compute.
2. **Weighted accepted work:** Only accepted events, with fixed weights 2 evidence, 3 replication, 4 correction, 1 compute. A useful intermediate baseline, not a defensible impact leaderboard: colluders select higher weight types, and acceptance inherits the reviewers' weaknesses.
3. **Separate role records:** No top-3 or cross-role total. Verified credit requires all gates (acceptance, independent sign-off, artifact check), deduplication, and at most two per actor × role × mission. Role recognition thresholds are 4 evidence, 3 replication, 2 correction, 4 compute. Thresholds are experimental switches not policy.

| Scenario | Raw/weighted top-three adversaries | Not useful among raw/accepted/role records | Genuine role credits, mean | Probability any colluder obtains role recognition |
|---|---:|---:|---:|---:|
| Base | 66.7% / 66.7% | 75.0% / 41.5% / 3.3% | 53.0 | 17.0% |
| Review capture | 66.7% / 69.3% | 75.0% / 55.9% / 28.4% | 53.0 | 100.0% |
| Hard capture | 66.7% / 69.3% | 75.0% / 57.4% / 33.4% | 53.0 | 100.0% |

"Any" counts each seed once; at least one actor from each of the phone, expert and compute categories received role recognition in all 500 seeds here. These stats do not measure equity within a category. Top-three fraction and per-record precision address different questions; no combined ranking is defined for role records. More selective recognition rejects some legitimate contributions; the ground truth, false record means and capture sensitivity are simulated assumptions and not evidence of deployed effectiveness. No benefit for independent outcomes should be inferred merely from passing the self-test.

## Decision and validation

For the pilot, ship signed, attributable role records only after review: role, linked accepted artifact/check, verification status, conflict check, recorded date, version and any correction. Don't ship numeric public leaderboards, automated badges, dollar-to-credit conversion or votes from outputs. Represent funding separately, optionally aggregate or anonymous. Allow delayed credit for reproduced or adopted results (including negative outcomes), and appeals and superseding decisions. Avoid caps that silently erase attribution: caps in this experiment govern eligibility for recognition, not historical records. Don't treat phone and expert roles as economically equivalent and don't set a quota to make their rate look equal.

Why not trust even role badges? The base toy case still gives at least one colluder recognition in 17% of seeds; shared-review capture brings it to 100%. Independent allocation and cross-review audits matter more than cosmetic point weighting. Run blinded calibration and random replicate audits on consented pilots; assess per-role acceptance precision, subgroup false denials, conflicts, correction delays, reviewer workload and appeals. Later compare different review assignments, varying independent reviewer availability, metadata privacy/no mandatory legal identity, adaptive gaming, uneven skill distributions, and legitimate contribution value under a holdout rubric. If reviewer independence cannot be established, retain a clearly marked pending record; it is more honest than awarding a score that appears definitive.


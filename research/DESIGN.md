# Coordination and evidence: initial design record

Status: provisional; a simulator tests hypotheses, not real-world contributor behavior. One bounded external mission audits historical public claims. The purpose is a cumulative evidence system usable by human and machine contributors, not a new pull-request host.

## Design choice

| Alternative | Strength | Why not begin there |
|---|---|---|
| Self-selected issues and ordinary review | Cheap, familiar, low friction | Repeated work and review starvation may be invisible. Retain as the empirical baseline. |
| Centrally assigned every minute | Easier to enforce global budgets | Brittle forecasts, loss of volunteer choice, coordinator capture. |
| Fully decentralized market and reputation | Local autonomy, permissionless matches | Early sparse supply, ambiguous truth, identity gaming, and expensive disputes. |
| Shared registry, bounded dispatch, mission-level authority | Keeps open discovery and opt-in work; review budgets and corrections auditable | Initial coordinating trust is real; export and independent appeals matter. Test first, not a permanent choice. |

A registry entry declares objective, expected evidence and safety tier, eligibility, estimated minutes, dependencies and observation keys. A claim, its source, the act of extraction and a review are separate records. An agent may propose work through a draft receipt; only an authorized human may make an institutional evidence or release decision. An offline CLI plus plain-text phone form tests the workflow. Use Git for source and versioned public exports, not as the sole home for private submissions; no uploaded secrets or fan-out to untrusted tools.

## Constructive proposal: count reviewer capacity before admitting work

Let task i have importance v_i, worker success estimate q_ij, expected contributor time t_ij, expected verifier time r_i, and downstream unblock estimate d_i. Among ready and compatible pairs (i,j), use rho_ij = q_ij (v_i + eta d_i)/(t_ij + lambda r_i) as an **ordering heuristic**, not a truth score. Raise lambda if eligible review demand outpaces capacity. Track queues separately by required reviewer credential and failure domain; a nominally idle reviewer in another lane is not equivalent. Keep a short-task allocation for new contributors and periodic exploration for disputed/new directions so present-day scores do not entrench incumbent models. Recompute after withdrawal or correction.

A necessary stability condition in any review lane is mean arriving work < effective mean available review work. For two passes with review time r and second-pass fraction f on the same pool, average demand is arrivals × r × (1 + f); independence, interruptions and reviewer availability reduce usable supply. This is not sufficient in bursty, gated or dependent workloads. Limit concurrent unreviewed claims, not accepted participation; when full, offer a verification or translation task rather than a fake activity.

If invalid candidates pass reviewer A and B at marginal rates p_A,p_B with conditional correlation rho, their joint miss is p_A p_B + rho sqrt[p_A(1−p_A)p_B(1−p_B)]. Assignment to different people or APIs may not change a shared failure mode. When evidence is material, compare independent methods or primary sources, not only identities. Conflicts are outcomes to preserve; do not resolve by voting.

## Admission and correction

1. Link to source and preserve original scope. Tag as proposal or observed; label a same-source independent reading as a check, not replicated measurement.
2. Route material disagreement to review. A person cannot review their own contribution. An AI-assisted observation can help, but two model outputs cannot confer scientific approval.
3. Review does not erase the first record. Updates supersede exact versions with reason and evidence. If a dependency is disputed or corrected, mark descendants as requiring re-evaluation; do not claim they were automatically corrected.
4. Use date, source version, scope and lineage to make evidence cumulative. Publish only the minimum allowed citation and disposition. Rights and existence of adequate human review are output gates.

## Recognition and scale

Keep separate attribution for useful discovery, replication, correction, curation, implementation and accessibility. Credit verified impact (including negatives) through reviewable evidence links, not submission volume, money, compute hours, employer or tokens. In a pilot, publish no global leaderboard. Once real observations exist, compare per-role milestones vs matched peer recognition; simulate collusion, identity splitting and delayed impact before offering privileges. No reputation can buy control, waive evidentiary rules, or determine anyone's human worth.

Expand only after independent checks repeatedly clear backlog, correction propagation and participant capacity on real work. Evaluate one more domain before generalizing the schema. Future distributed computing should start with bounded, signed inputs and reproducible verifiers on intentional opt-in devices, with no remote shell, not with pooled consumer subscriptions or arbitrary volunteer jobs. Distributed model training is a later independent research program, not a requirement for the pilot.

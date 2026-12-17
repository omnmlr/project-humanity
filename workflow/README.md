# Project Humanity: local evidence audit

A one-steward prototype for coordinating small public-source fact checks. A person or an AI can take an affordable source-reading assignment, record what the cited cell actually says, and pass it to another operator for a separate reading. No credentials, network calls, dependencies, external models, or hosted service are required by the workflow. Operators open the sources separately. This is not a platform launch, clinical research, a live market-price feed, or proof the coordination policy works at scale.

Requires Python 3.10+ (tested with 3.12.16 on Linux). Keep the SQLite database on the local machine, out of Git. Newly created files use a restrictive process umask where supported. All commands below accept a global `--db PATH` option **before** the subcommand; defaults to `humanity.sqlite3`.

Existing v1 prototype database: make a local backup, then run the same CLI’s init command to migrate in place. No inputs or old receipts need to be re-entered.

## Real source, replayed roles

Run the complete workflow with four attributed historical locators, no automation outside the local program:

    python demo_nbs.py --db /tmp/ph-nbs-replay.sqlite
    python humanity.py --db /tmp/ph-nbs-replay.sqlite export
    python -m unittest -v

The demo actors are synthetic and the value inputs are fixed historical findings, not live volunteers or independent readers. It should show Enugu rice agreement (₦2,600 per kg) and an unresolved national April 2025 yam conflict (₦2,249.08 vs ₦2,240.08). Data provider: [National Bureau of Statistics, Selected Food Price Watch, April 2025](https://microdata.nigerianstat.gov.ng/index.php/catalog/162/download/1229/Selected_Food_Report_Apr25.pdf#page=6). The yam executive summary and chart disagree; published growth rates support the chart interpretation but do not amend the publisher's report. Only attributed facts and locators are included, not report content or table dumps.

## Start a fresh audit

    python humanity.py init
    python humanity.py register reader-01 --kind human --domain household-a --skill source-reading
    python humanity.py register reader-02 --kind human --domain household-b --skill source-reading
    python humanity.py register steward --kind human --domain stewardship --skill source-reading --steward
    python humanity.py add-task enugu-rice-panel --question "April 2025 Enugu state mean for one kg local rice sold loose" --source "https://microdata.nigerianstat.gov.ng/index.php/catalog/162/download/1229/Selected_Food_Report_Apr25.pdf#page=6" --locator "National rice panel, Enugu highest (not national mean)" --unit "NGN per kg" --skill source-reading --minutes 5
    python humanity.py take reader-01 --minutes 10

The returned form card includes task ID, revision, role, source, exact locator, unit, and private intake code. The contributor reads the source without seeing an expected value. Then the steward submits the form, replacing INTAKE_CODE and VALUE with actual returned inputs:

    python humanity.py submit reader-01 enugu-rice-panel --revision 1 --role extract --intake-code INTAKE_CODE --outcome value --value VALUE
    python humanity.py take reader-02 --minutes 10 --role review

Give the reviewer a fresh copy of the assigned card, not the first person's answer. Use the matching reviewer intake code and same command with `reader-02` and `--role review`. See all CLI options with `python humanity.py --help`.

### Phone workflow (no terminal for the contributor)

Send the assigned participant their own form card privately and ask for this small reply. They need only open the source link on a phone or use an allowed low-bandwidth copy. Do not send the first reading to the reviewer.

    Task ID / revision:
    Role (extract or review):
    Intake code from my assignment:
    Outcome (value / not-found / unreadable):
    Numeric value (if present, use . for decimal; no thousands separators):

`not-found` means the requested entry was not found in the supplied locator after inspection. `unreadable` covers upstream blocking, ambiguous labels, missing tools or inaccessible materials; do not guess. If source reading takes longer than your reservation, tell the steward rather than sending stale intake. Phone relay was designed and documented, not tested with independent human volunteers.

AI contributors get the same form. The human operator records their kind and declares shared data/operator/model lineage when meaningful. Never send credentials, private conversations, personally identifying information or raw source copies to the toolkit. A reviewed export contains pseudonyms and attributed observations; inspect it before sharing. The tool intentionally cannot check whether a source is public or whether a pseudonym is truthful. Code and values are snapshotted separately from the organizational meaning of independence.

## What counts as checked

- `open`: no reading. `awaiting-review`: exactly one reading. Never treated as verified.
- `source-checked`: two matched numeric values at one locator, from distinct actor aliases and declared independence domains.
- `contested`: the readers disagreed. `inconclusive`: at least one could not read the source. `source-not-found`: both reported the entry missing. None is an accepted numeric claim.
- Register duplicate representations with `link-locators TASK1 TASK2`, then inspect them any time with `compare-locators TASK1 TASK2`. Link before collection where possible. Status and export carry the linked comparison, the current revisions, historical comparison snapshots, and an explicit claim hold on both member tasks when the comparison is unresolved or conflicts. An individual `source-checked` entry is only a finding about its locator. Automated consumers must inspect each task’s top-level `claim_hold` and never use a held value as the accepted answer. Agreement remains within-source, not independent empirical replication. The steward confirms that questions, geography, dates and units match; different locator strings do not prove different cells.
- Edition provenance: use `--edition-sha256` when the report binary has actually been hashed locally. Both members of a link must have matching digests or both omit them. The toolkit never downloads or validates a digest; without one, matching source URLs are explicitly labeled URL-only, not byte-pinned. The NBS replay is URL-only.
- Corrections: the steward can call `reopen steward TASK --revision N --reason wrong-cell` after existing reservations expire or are explicitly released. Prior receipts and the replaced paired comparison remain recorded. Reopening puts linked claims on hold until the current edition readings can be compared again. An open revision never inherits the prior revision's checked status. For a changed source or task definition create a new task ID; this pilot does not yet link replacement tasks.
- Shared export excludes assignment codes, domains and timestamps and withholds individual receipts until both roles submit. It includes historical checked or contested pairs with a current flag, so downstream users must consider current status, not select an old value. It is a snapshot, not an append-only external audit log, an admission mechanism, or a publication action.

## Next evidence, not claims

The assignment heuristic matches exact skills and available minutes, prefers finishing review over starting new reads, then uses priority, duration and task ID. Time is estimated; the result is neither a scheduling proof nor a measure of societal value. Formal dependencies, blind independent review across large programs, intentional redundancy beyond two readers, consensus adjudication, lifecycle notifications, reviewer trust and assignment delegation are outside this prototype. Guardrails model one trusted steward; a user controlling the DB can fabricate alias/domain records or directly edit rows. A shared or public deployment needs authenticated actors, consent-aware attribution, signed receipts and verified domain diversity. Do not run this as a public server.

Next pilot: compare one-pass extraction with two-reader extraction plus adjudication on matched, held-out cells across multiple report editions. Record overlooked disagreements, false acceptances, useful yield, and review minutes. Run human and model reviews separately; agreement about what a publisher wrote does not determine whether that underlying data is correct.

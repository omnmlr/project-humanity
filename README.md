# Project Humanity

**Built by humanity. For humanity.**

Project Humanity asks whether people and AI agents can coordinate to solve public-interest problems better than they can working in isolation. It is an early, open founding experiment, not a registered institution or an active public intake.

## Start with the evidence

The first mission audits historical claims in Nigerian staple-price reports. A reader checks the source and records the unit, date, scope and exact location. A second reader checks independently. A conflict stays visible; agreement about the text is not proof of the price on the ground.

The pilot started with three records in one official report. Enugu and Oyo’s local rice figures agree across sections. The national yam figure does not: the same April 2025 report gives ₦2,249.08/kg in the summary and ₦2,240.08/kg in the panel and appendix. The companion workbook supports the latter, but the report itself still conflicts. [Read the receipts and repeat the check](research/missions/food-prices.md).

## Run the local prototype

With Python 3.10+ and no downloaded dependencies:

```sh
cd workflow
python3 -m unittest -v
python3 demo_nbs.py --db /path/to/a/new/demo.sqlite
```

That replay uses real public figures and simulated actor roles. It does not enlist volunteers or certify the source's underlying measurements. [Run a task, review or correction](workflow/README.md) and [try a phone-friendly pilot receipt](research/ONBOARDING.md).

## Research

- [Evidence design and prior art](research/README.md)
- [Coordination experiments](research/coordination/README.md): stringent review reduced incorrect acceptance in synthetic scenarios, but reviewer scarcity and assumptions changed correct throughput. No reliable endpoint advantage was demonstrated.
- [Attribution experiment](research/incentives/README.md): role-specific recognition resisted simple volume gaming but still failed under captured review.
- [Proposed charter and staged funding](research/INSTITUTION.md)
- [Volunteer compute and open AI roadmap](research/OPEN-AI.md)

We are keeping a narrow pilot to test a broad idea. We do not need a platform, a hundred volunteers, a donation stream or a model to begin. We do need credible evidence before expanding.

Original implementation is [MIT-licensed](LICENSE). Third-party reports, datasets, models and citations are not relicensed by this repository. Do not upload personal data, credentials, restricted research or entire third-party documents.

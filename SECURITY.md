# Security and privacy

The prototype is **offline, single steward and local only**. Do not expose it as a service or let untrusted people run commands on the steward's machine. Actor aliases and domains are declarations; the SQLite file holder has full authority. An intake code is a short-lived form reference, not a network credential.

Use public authorized sources, no embedded credentials or signed links, and no personal data in the task description, path or export. Inspect shared exports even when the tool omits intake codes and first-reader values. Keep databases and backups out of Git. A matching source URL does not prove content identity; a steward-supplied hash documents an observation, and the CLI does not fetch the source or verify its bytes.

If you discover a serious defect, report it privately to the repository maintainer through a channel you have verified, with affected version, consequence and an option to reproduce safely. Do not post private inputs, credentials, unsafe code or operational abuse instructions. Do not infer that GitHub private vulnerability reporting is enabled.

A future shared service requires separately reviewed authentication, authorization, privacy and retention, rate/resource limits, independent review, incident response and revocation. No public network deployment is part of the current pilot.

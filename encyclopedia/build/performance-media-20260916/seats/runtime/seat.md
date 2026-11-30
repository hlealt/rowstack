---
harness: codex
model: gpt-5.6-sol
effort: 3
tags: [r36h, gaming, investigation]
---
# runtime

Question: what are measured costs of the deployed Encyclopedia draw/navigation operations on the handheld? Sole SSH owner. Read r36h/procedures/console-ssh.md, scripts/console.py, reference/performance-levers.md and encyclopedia/app.py, theme.py, find.py, reader.py. Use console.py (uv run --with paramiko python -X utf8 if needed) for read-only SSH. First inspect mounts, processes, clocks, available memory and live source identity. Do NOT stop/restart application, change settings, inject buttons, take over screen, deploy fixes or write app data. Headless isolated profiling with SDL dummy/software surface and no preference writes is allowed; temporary probe only /tmp if necessary. Compare input vs drawing vs transitions, obtain reproducible timings and caveats. Read coding skill before creating any probe. Coordinate media seat: ask parent for its inventory needs; you own remote calls. Return one-page evidence with commands and measured results, not committed diagnosis.

Workspace root C:/Users/henri/Documents/second-brain. Relative r36h paths start at areas/gaming/vintage/r36h/. Read r36h/CLAUDE.md and encyclopedia/CLAUDE.md and required status first. Do not edit any application, Row Stack file or shared document. No subdelegation. Return report through native agent message; parent maintains status. User requested investigate, not fix. No web research needed for source evidence.


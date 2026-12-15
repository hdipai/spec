# HDIP specification

High Density Instruction Protocol: how an instruction is stated densely, how a request is engineered
(output budgets, compaction, cache rules), how agents hand work to each other, and how savings and
quality are measured. HDIP Bridge (`tbridge/`) is the reference implementation.

| File | What it is |
|---|---|
| [hdip-0.1.md](hdip-0.1.md) | The specification, version 0.1 (draft) |
| [schemas/](schemas/) | JSON Schemas: agent Brief and Report, savings event, latent offer |
| [examples/](examples/) | Example envelopes and the instruction-line test vectors (`lines.json`) |
| [reference/hdip_line.py](reference/hdip_line.py) | Reference reader/writer/renderer for instruction lines (conformance level L1), stdlib only |
| [tests/test_spec.py](tests/test_spec.py) | Conformance checks: `python -m unittest discover -s spec/tests` |
| [CHANGELOG.md](CHANGELOG.md) | Changes between versions |

## Map of the spec

| Section | Topic | Profile it matters most for |
|---|---|---|
| 3 | Instruction line: grammar, opcodes, vocabularies, rendering | all |
| 4 | Output budgets, detail levels, output policy, quality floor | local, cloud |
| 5 | Conversation compaction: passes, invariants, markers | agent, chat |
| 6 | Cache-aware request rules, per-request controls | agent, cloud |
| 7 | Agent envelope: Brief and Report; agent to tool | agent |
| 8 | Latent channel extension (experimental) | local, agent |
| 9 | Measurement and reporting | all |
| 10 | Conformance levels L1 to L4 | all |

## What is public and what is not

The spec defines formats, behaviour other parties can observe, and measurement. It deliberately leaves
out how the reference implementation decides what to rewrite (filler detection, rewrite and summary
prompts, classifiers, learned budgets), in line with the research site's posture.

## Where the reference implementation stands (PC repo commit 186d307)

| Spec item | Status |
|---|---|
| Instruction line, Unicode form (3) | Studio reads and writes it (`app.html`) |
| ASCII form `[[ ]]`, `D:` field, escaping (3.2) | New in the spec; Studio shows them as generic constraints until updated |
| Output policy and budgets (4) | Implemented (`optimizer.py`) |
| Quality floor, per-class detail escalation (4.4) | Partly: fixed richer Balanced budgets for compare and analysis; not yet driven by measured quality |
| Compaction and markers (5) | Implemented (`compactor.py`) |
| Cache rules C1 to C6 (6) | Implemented; C7 (adding a breakpoint after a summary) not yet |
| `X-HDIP-*` headers (6.3) | Implemented, with `X-Bridge-*` aliases; both stripped before forwarding |
| `X-HDIP-Report` response header (6.4) | Not yet (reports go to the stats log) |
| Brief and Report (7) | Not yet; Claude Code gets a fixed terse-brief system line for now, envelope is next |
| Latent extension (8) | Experiment in progress on local Gemma |
| Savings events (9.4) | Implemented: all five sources, optional `hdip` and `quality` fields; Impact shows agent and bench |
| Dialects and reading test, `X-HDIP-Dialect` (3.8) | Not yet; the proxy always sends plain directives, and Studio shows the line |
| Agent to tool, `X-HDIP-Tools` (7.5) | Not yet; tool calls pass through unchanged |
| Executor tiers, `X-HDIP-Tier` (4.5) | Not yet; everything runs as `assist` today |
| Usage meter, `X-HDIP-Meter` (4.6) | Not yet |
| Compaction modes `proxy`/`model`/`off` (5.6) | `proxy` and `off` implemented; `model` not yet |

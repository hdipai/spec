# HDIP changelog

## 0.1 (2026-12-13, draft)

First written version. Formalizes what HDIP Bridge 0.2.0 (then named Translation Bridge) already does (instruction line,
detail levels and output policy, compaction, cache rules, savings events) and adds:

- an ABNF grammar for the instruction line, an ASCII alias (`[[ ]]`, `<>`, `!`, `<=`), escaping, `D:`
  detail field, `tok` unit and `X-` extension fields;
- the quality floor rule (section 4.4);
- output policy must state that explicit sender instructions take precedence (4.2);
- C5 restated: rewritten user turns must be reproduced byte-for-byte on every later call (a
  measured cache-share drop traced to earlier turns reverting to the client's wording);
- an agent-to-tool section (7.5): tool modes `json`, `search`, `code`, `search+code` chosen per model,
  rules T1 to T6, `X-HDIP-Tools`, and cost per solved task with billed cache accounting (9.5);
- per-model dialects (`line`, `ascii`, `terse`, `pseudo`) chosen by a published reading test, with a
  legend rule, a never-longer rule and family-level assignment (section 3.8, `X-HDIP-Dialect`);
- `X-HDIP-*` request headers, with `X-Bridge-*` kept as aliases;
- the agent Brief and Report envelope (section 7);
- an experimental latent channel extension with a required text shadow (section 8);
- the measurement and benchmark reporting rules (section 9) and conformance levels (section 10).
- Latent stub revised after the first Gemma runs: `layer` may be a list or `"all"`, kv-cache shape
  fields, structured `projection` with `within_model` / `cross_model` scope, and `aux` side inputs
  (for example `ple_ids`).
- Executor tiers `assist` and `light` (4.5), optional usage meter (4.6), compaction modes
  `proxy` / `model` / `off` (5.6), `X-HDIP-Tier` and `X-HDIP-Meter` controls, and per-tier,
  score-cost-time reporting with published losses (9.5). Motivated by the Freehand harness study
  (arXiv:2612.02442).
- Budget profile (4.3) and compaction parameters (5.2, 5.5) are now described in words; exact values
  are implementation settings and no longer listed (2026-12-16).

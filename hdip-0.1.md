# High Density Instruction Protocol (HDIP) 0.1

Status: draft. Date: 2026-12-13. Identifier: `hdip/0.1`.
Reference implementation: HDIP Bridge (`tbridge`, this repository).

The key words MUST, MUST NOT, SHOULD, SHOULD NOT and MAY are used as in RFC 2119.

---

## 1. What HDIP is

HDIP is a translator from human language to machine instructions: the protocol for the layer between
whoever writes an instruction (a person, an app, or an agent) and the model that executes it. It does
three things:

1. **Speaks to each model in the densest form it reliably follows.** A request is reduced to its
   operation, object, constraints and output shape (the *instruction line*, section 3), which any
   party can read, render back to plain language and audit. The line is then sent in the *dialect*
   that the executing model has been shown to follow (3.8): the line itself, its ASCII form, terse
   directives or pseudo-code.
2. **Engineers the request, not only the prompt.** It sets output budgets (section 4), compacts
   conversation history (section 5) and keeps provider prompt caches valid (section 6). Most of the
   savings come from here, especially from output, which dominates latency.
3. **Measures what it saved, honestly.** Every claim of savings is tied to a defined measurement with a
   quality score next to it (section 9).

HDIP applies to three kinds of exchange, in this order of priority:

| Profile | Exchange | Where savings come from |
|---|---|---|
| **Agent** (section 7) | agent to subagent, agent to agent, agent to tool-using model | structured briefs and bounded reports, history and tool-output compaction, cache discipline |
| **Local** | app or agent to a model on the user's machine (Ollama, LM Studio, llama.cpp) | output budgets and compaction cut wall-clock time directly on limited hardware; the latent extension (section 8) is possible here |
| **Cloud** | app or agent to a hosted model API or chat UI | fewer billed tokens, cache hits, shorter waits |

### 1.1 Principles

- **P1. Meaning is preserved.** A conforming translator never drops a requirement, a named entity, a
  number, code, or quoted text. When in doubt it leaves text unchanged.
- **P2. The sender stays in control.** A length or format the sender states always beats a default
  budget. Every transformation can be turned off per request (section 6.3).
- **P3. Translations are visible.** The user can always see what was actually sent next to what they
  wrote, and the instruction line can always be rendered back to plain language. HDIP is meant to show
  people how natural language becomes machine-actionable instructions, not to hide it.
- **P4. Savings are measured, not assumed.** Estimated numbers are labelled as estimates. Results that
  came out worse are reported, not clamped to zero.
- **P5. Quality has a floor.** Shorter is only better while the task is still fully done (section 4.4).

### 1.2 What this specification does not define

How a conforming implementation decides *what* to rewrite (its filler detection, rewrite prompts, task
classifiers, summarization prompts, routing and learned budgets) is left to implementations. This
document defines formats, behaviour that other parties can observe, and how results are measured.

---

## 2. Terms

- **Sender**: the party that writes the instruction (person, app, or orchestrating agent).
- **Executor**: the model that carries it out.
- **Translator**: the HDIP component between them (a proxy, an app, a browser add-on, or a library).
- **Turn**: one message in a conversation.
- **Detail level**: one of `min`, `bal`, `full` (section 4.1).
- **Opcode**: the code for the operation a request asks for (section 3.3).
- **Estimated tokens**: `ceil(characters / 4)`. Any number derived from it MUST be labelled estimated.
- **Measured tokens**: token counts reported by the executor (API `usage` fields or equivalent).

---

## 3. The instruction line

The instruction line is the canonical dense form of one instruction.

```
⟦SUMM⟨quarterly_report⟩|FMT:•list|LEN≤5•|¬jargon|AUD:executives|LANG:en⟧
```

reads as: *Summarize the quarterly report as bullet points, at most 5 bullet points, no jargon, for
executives, in English.*

### 3.1 Two wire forms

An instruction can travel in either of two forms:

- **Canonical form**: the instruction line itself. Used between HDIP-aware parties (agent briefs,
  logs, the Studio view, audit trails) and for display.
- **Rendered form**: the same constraints written as short natural-language directives, for example
  `Output: Under 120 words. No preamble or closing remarks.`

A translator sending to an executor that was not trained on HDIP SHOULD send the rendered form, since
models follow plain directives more reliably than unfamiliar notation, and Unicode brackets can cost
several tokens each. Both forms carry the same constraints; a conforming renderer MUST be able to
produce the rendered form from any valid line (round trip, section 3.6).

### 3.2 Grammar

ABNF (RFC 5234), with Unicode code points written literally:

```
line        = open head *( "|" field ) close
open        = "⟦" / "[["                     ; ASCII alias "[["
close       = "⟧" / "]]"
head        = opcode [ lt object gt ]
lt          = "⟨" / "<"
gt          = "⟩" / ">"
opcode      = 2*5UPPER / "?OP"               ; "?OP" = unknown operation
object      = "∅" / atom                     ; "∅" = no object
field       = topic / fmt / tone / aud / lang / detail / must / mustnot / only
            / length / count / entities / ext / free
topic       = "RE:" atom
fmt         = "FMT:" code
tone        = "TONE:" code
aud         = "AUD:" atom
lang        = "LANG:" langtag                ; BCP 47, e.g. en, bn, pt-BR
detail      = "D:" ( "min" / "bal" / "full" )
must        = "+" atom
mustnot     = ( "¬" / "!" ) atom
only        = "ONLY:" atom
length      = "LEN" cmp number [ unit ] / "LEN:" atom
count       = "N" cmp number [ unit ]
entities    = "@" atom *( "," "@" atom )
ext         = "X-" 1*( UPPER / DIGIT / "-" ) ":" atom
free        = atom                           ; any other text: a free-form constraint
cmp         = "≤" / "≥" / "≈" / "=" / "<=" / ">=" / "~"
unit        = "w" / "s" / "¶" / "•" / "ln" / "pg" / "ch" / "sl" / "tw" / "n" / "tok"
number      = 1*DIGIT
atom        = 1*( achar / escaped )
achar       = %x20-7B / %x7D-7E / %x80-10FFFF   ; any character except "|" and controls
escaped     = "\" ( "|" / "⟧" / "]" / "\" )
UPPER       = %x41-5A
```

Notes:

- Spaces inside an atom are written as `_`. A literal `_` is written `\_` only where ambiguity matters;
  renderers MAY show `_` as a space.
- `close` ends the line at the first unescaped `⟧`, or `]]` in the ASCII form.
- The first field after the head that cannot be read as any named field is a `free` constraint.
  Unknown fields MUST be preserved verbatim and rendered as-is, never dropped.
- `ext` fields (`X-NAME:value`) are reserved for extensions. A reader that does not understand one MUST
  preserve it and MAY omit it from the rendered form.

### 3.3 Opcodes

| Code | Operation | | Code | Operation |
|---|---|---|---|---|
| `GEN` | Generate (write, draft, create) | | `EXTR` | Extract |
| `SUMM` | Summarize | | `CLS` | Classify |
| `EXPL` | Explain | | `RETR` | Find, look up |
| `ENUM` | List, brainstorm | | `REC` | Recommend |
| `CMP` | Compare | | `EDIT` | Edit, rewrite, proofread |
| `ANLZ` | Analyze, review, assess | | `BUILD` | Build (software, artefacts) |
| `FIX` | Fix, debug | | `CALC` | Calculate |
| `PLAN` | Plan, outline | | `TEST` | Check, verify, test |
| `XLAT` | Translate between languages | | `ANS` | Answer a question |
| `XFRM` | Convert between formats | | `ACT` | Do (perform an action, agents) |

`?OP` marks an instruction whose operation the translator could not determine. A translator MUST NOT
add an output budget to a `?OP` instruction.

### 3.4 Field vocabularies

**Formats (`FMT:`)**: `•list` bullet points, `list` numbered list, `tbl` table, `json`, `md`, `csv`,
`yaml`, `code`, `steps`, `para` paragraphs, `email`, `letter`, `essay`, `report`, `blog`, `web`,
`deck` slides, `tweet`, `poem`, `haiku`.

**Tones (`TONE:`)**: `frm` formal, `cas` casual, `frnd` friendly, `pro` professional, `terse`,
`hum` humorous, `pers` persuasive, `tech` technical, `simple`, `warm`, `acad` academic, `play` playful,
`pol` polite, `conf` confident, `emp` empathetic, `enth` enthusiastic, `neut` neutral, `ser` serious,
`up` upbeat, `calm`.

**Length units**: `w` words, `s` sentences, `¶` paragraphs, `•` bullet points, `ln` lines, `pg` pages,
`ch` characters, `sl` slides, `tw` tweets, `n` items, `tok` tokens.

Vocabularies are open: an unknown code is carried and rendered verbatim.

### 3.5 Canonical field order

A writer SHOULD emit fields in this order so that the same instruction always produces the same bytes
(which keeps caches and logs comparable): head, `RE:`, `FMT:`, constraints (`+`, `¬`, `ONLY:`, `LEN`,
`N`, free) in source order, `TONE:`, `AUD:`, `LANG:`, `D:`, entities, `X-` extensions.

### 3.6 Rendering and round trip

A conforming renderer turns each field into a plain-language clause:

| Field | Rendered as |
|---|---|
| head | "Summarize quarterly report." (opcode verb + object, `_` as space) |
| `FMT:tbl` | "Format: a table." |
| `LEN≤5•` | "Length: at most 5 bullet points." |
| `¬jargon` | "Avoid: jargon." |
| `+sources` | "Required: sources." |
| `ONLY:code` | "Output only code." |
| `AUD:executives` | "Audience: executives." |
| `LANG:bn` | "Respond in Bengali." |
| `D:min` | "Detail level: minimal." A translator also applies that level's output policy (4.2). |
| `@Acme,@Q3` | "Named: Acme, Q3." |

Round trip requirement: for any line `L`, `parse(write(parse(L)))` MUST equal `parse(L)`, in both the Unicode and the ASCII form.
English to line to English is *not* required to reproduce the original wording, only its constraints.

### 3.7 Ambiguity report

A translator that produces a line from natural language SHOULD also report what it could not resolve,
as a list of `{level: "hard" | "soft", issue, suggestion}`. `hard` means the executor is likely to do
the wrong thing (no operation found, a referenced object that is not present); `soft` means a likely
quality loss (unknown audience, vague words such as "good" or "some"). The Studio view shows these to
the user before sending.

### 3.8 Dialects

The instruction line fixes *what* is asked. A dialect fixes *how it is written* for a given reader.
Models differ in which dense forms they read reliably: open models of 3B to 12B parameters read
unexplained logic symbols almost never (Gemma 3 12B scored 0% on every operator tested in MetaGlyph,
arXiv:2601.07354), weaker models are the most sensitive to format, while structured English and
pseudo-code are read well across sizes (Telegraph English, arXiv:2605.04426; Mishra et al., EMNLP 2023).
One fixed surface form therefore cannot be the densest usable form for every model.

| Dialect | Code | Example (same line as section 3) |
|---|---|---|
| Line | `line` | `⟦SUMM⟨quarterly_report⟩\|FMT:•list\|LEN≤5•\|¬jargon\|AUD:executives⟧` |
| ASCII line | `ascii` | `[[SUMM<quarterly_report>\|FMT:•list\|LEN<=5•\|!jargon\|AUD:executives]]` |
| Terse | `terse` | one directive per line: `Summarize: quarterly report` / `Avoid: jargon` / `Format: bullets, max 5` / `For: executives` |
| Pseudo-code | `pseudo` | `summarize(quarterly_report, format=bullets, max_items=5, avoid=[jargon], audience=executives)` |

Rules:

- All dialects carry the same constraints and MUST round-trip to the same parsed line (3.6).
- **Constraints first, verbatim.** In every dialect, prohibitions (`¬x`), exclusivity (`ONLY:`) and
  scope limits come before other fields and are carried in the sender's words, never paraphrased.
- **Legend.** A translator that sends `line` or `ascii` to an executor not trained on HDIP MUST send a
  fixed legend once, in the system position, byte-identical across requests (6, C1), unless the
  reading test showed the executor needs none.
- **Never longer.** If the chosen dialect, counted in the executor's own tokenizer and including any
  legend amortised over the session, is longer than the plain rendered form, the translator MUST send
  the rendered form. A parse failure or retry caused by a dialect counts against HDIP's savings (9).
- **Reading test.** A dialect is assigned to a model by a reading test: a fixed probe set of
  instructions in each dialect, with and without the legend, that checks whether the model obeys each
  hard constraint, checked by code (forbidden and required words, exclusivity, length and count caps,
  format such as bullets, table or JSON, language). The translator picks the shortest dialect whose
  pass rate is within 2 points of the best form tested, plain prose included. The probe set and
  results are published with the dialect table.
- **Assignment.** The dialect table maps a model identifier to a dialect. An implementation MAY assign
  a dialect to a model family (for example `family:gemma4`) once the reading test has passed it on at
  least two sizes of that family; a per-model result always overrides the family entry. A model with
  no result gets `terse`. Bare symbols (`line` without a legend) SHOULD NOT be assigned to models of
  12B parameters or fewer without a passing reading test.
- The dialect is chosen per request with `X-HDIP-Dialect: auto | line | ascii | terse | pseudo` (6.3);
  `auto`, the default, uses the dialect table.
- Dialect (how the instruction is written) is independent of tier (4.5, how much the translator
  decides).

---

## 4. Output budgets and detail levels

Output tokens are generated one at a time and dominate latency and cost on every class of model. The
largest single saving HDIP makes is telling the executor how much to write.

### 4.1 Detail levels

| Level | Code | Intent |
|---|---|---|
| Minimal | `min` | The bare minimum that fully does the task. |
| Balanced | `bal` | Direct answer with the reasoning a reader needs. Default for chat. |
| Thorough | `full` | Keeps supporting detail: reasons, one example, tests. |

The detail level is chosen per request (section 6.3), per connection, or by the user's default.

### 4.2 Output policy

A translator applies a detail level by adding an **output policy**: a short block of directives in the
system position. The policy MUST:

- forbid preamble, restating the request, and closing remarks, offers or follow-up questions;
- forbid unrequested alternatives at `min` and `bal`;
- give per-task-class length ceilings that apply *only when the sender did not set a length*;
- be byte-identical for every request at the same detail level and profile (section 6).
- state that the sender's explicit instructions take precedence over the policy: a request to repeat
  the question, explain at length, list alternatives or use a given format overrides the policy's
  defaults. (Without this sentence, one hosted model's IFEval score fell 11 points, all on prompts
  that asked it to repeat the request.)

The policy SHOULD be stated as per-task-class ceilings inside one fixed block, rather than as a budget
computed per request, so the executor applies the ceiling that fits the task and the system prefix
stays cacheable.

**Agent policy.** When the request carries tools or tool results, the translator MUST use the agent
policy instead: terse prose with no preamble, recap or closing offers, and an explicit statement that
the policy does not limit tool calls, code or file content.

### 4.3 Default budget profile (informative)

Implementations choose and tune the exact ceilings; they are implementation settings and are not
part of this specification. The table gives the shape of a profile.

| Opcode | `min` | `bal` | `full` |
|---|---|---|---|
| `ANS` | a few sentences | a short paragraph | a few paragraphs |
| `EXPL` | a short paragraph | a paragraph or two | several paragraphs, one example |
| `SUMM` | a few sentences | a short paragraph | a few paragraphs |
| `ENUM` | a few one-line items | several one-line items | a longer list |
| `GEN` | a short draft | a medium draft | a full draft |
| `REC` | top pick, one line | a short list, one line each | a short list, one reason each |
| `CMP` | a short table | a table and a brief recommendation | a table and a verdict |
| `PLAN` | a few steps | several steps | a fuller list of steps |
| `ANLZ` | a few findings | several findings with evidence | more findings, with evidence |
| `FIX` | corrected version only | corrected version only | plus a brief explanation |
| `EDIT` | revised text only | revised text only | plus a list of key changes |

When a per-message budget is used (for chat UIs with no system position), it is appended to the
message in rendered form: `Output: <budget>. No preamble or closing remarks.`

### 4.4 Quality floor

A budget that makes the answer fail the task is a regression, not a saving. A conforming optimizer:

- MUST NOT add a budget when the sender stated a length, a format with an inherent length, or a
  brevity word ("one-liner", "briefly", "TL;DR");
- SHOULD track measured quality per task class (section 9.3) and raise the default detail level for a
  class whose measured quality at the current level drops by more than one point on the 1 to 5 scale.
  (Observed on the reference implementation: analytical comparisons at `bal` scored 2 of 5 against
  5 of 5 for the original on a local 12B model, while explanations held at 4 to 5.)

### 4.5 Executor tiers

How much a translator should decide for the executor depends on how capable the executor is.
Independent evidence from agent harnesses: a harness with a ~200-word prompt that describes the
runtime and prescribes no workflow beat first-party harnesses with multi-thousand-word prompts on
frontier models, at lower cost, but lost to them by 5 to 7 points on lower-tier models (Freehand,
arXiv:2612.02442). HDIP therefore defines two intervention tiers:

| Tier | Code | For | Translator behaviour |
|---|---|---|---|
| Assist | `assist` | small and mid-size models, most local models | rewrite user turns per C5 (chat profile), full output policy with per-class ceilings, proxy compaction (5), structured briefs (7) |
| Light | `light` | frontier models | no prompt rewriting; the policy keeps only the format rules (no preamble, no restating, no closing offers) and states the sender's own constraints; no per-class ceilings unless the sender chose a detail level; compaction per 5.6 |

- The tier is chosen per connection or per request (`X-HDIP-Tier: assist | light | auto`, 6.3).
  `auto` (the default) uses a per-model table that the implementation maintains from measurements
  (9.5); a model with no measurements is treated as `assist`.
- In both tiers the policy states constraints and describes, it does not prescribe a workflow
  (search order, verification steps, tool preferences). Workflow rules belong to the sender.
- Results MUST be reported per tier (9.5). A translator MUST NOT claim quality gains on a tier where
  it has measured none; on frontier models HDIP's claim is measured savings at equal quality.

### 4.6 Usage meter (optional)

A fixed budget is a decision made for the executor; a meter gives the executor the numbers and lets it
decide. In the agent profile a translator MAY append a one-line usage meter to the newest tool result
or user turn:

```
[hdip-meter turn=12 ctx=18.4k in=210k cached=71% out=9.8k cost=$0.42 elapsed=6m12s]
```

Fields: turn index, current request size in tokens, cumulative input tokens and their cached share,
cumulative output tokens, cumulative cost (omitted for local models) and elapsed time. Rules:

- The meter reports; it MUST NOT contain instructions ("be brief", "you are over budget").
- It is added only to the newest turn and removed from earlier turns before forwarding, so the cached
  prefix never changes (C2, C5).
- Values come from executor usage where available and are rounded so the line stays short.
- `light` tier SHOULD prefer the meter over fixed per-class ceilings; `assist` tier MAY use both.
- A meter's effect is measured like any other mechanism (9.5 ablations).

---

## 5. Conversation compaction

Chat apps and agents resend the whole history on every call, so history is usually most of the input.
Compaction replaces old parts of it with shorter equivalents.

### 5.1 Passes

A conforming compactor runs these passes, cheapest first, and stops when the conversation fits:

1. **Trim old tool output.** A tool result outside the recent window that is longer than the trim
   limit keeps its head and tail, joined by a trim marker (5.4).
2. **Drop repeats.** A long text block identical to an earlier one becomes a pointer to the earlier
   message (5.4).
3. **Summarize a prefix.** If the conversation is still over the threshold, everything before a
   *safe cut point* is replaced by a summary, prepended to the turn at the cut point.

### 5.2 Invariants

- **Leading system content is never compacted.**
- **The recent window is never touched.** Messages within the most recent `keep_recent` tokens
  pass through unchanged.
- **Safe cut points only.** A summary cut MUST fall on a plain user turn: never inside a tool call and
  its result, never between an assistant tool call and the tool result that answers it.
- **Determinism.** Passes 1 and 2 MUST be deterministic. The same history MUST compact to the same
  bytes on every call, so that provider caches stay valid (section 6).
- **Summaries are cached by prefix.** A summary is keyed by a hash of the exact messages it replaces,
  as the client sent them. A summary is generated once and reused on every later call; a later summary
  SHOULD build on the latest earlier summary rather than re-reading messages already summarized.
- **Fail open.** If summarization fails or returns nothing, the translator sends the history without
  pass 3, never a broken one.

### 5.3 Summary content

A summary MUST keep: the user's goals and preferences, decisions, facts, numbers, names, file paths,
identifiers, code still in use, open questions and unfinished tasks. It SHOULD drop greetings,
superseded drafts, replaced failed attempts, and verbose tool output whose conclusion can be stated.
It MUST NOT add anything that is not in the conversation.

Compaction quality is measured by recall (section 9.3): facts stated early in the conversation must
still be answerable after compaction.

### 5.4 Markers

Compaction markers are visible to the executor, so their shape is part of the protocol. Each is one
line in square brackets that names the translator:

```
[Summary of the earlier conversation, written by <translator> to save tokens]
<summary>
[End of summary. The conversation continues below.]

[... <n> characters of earlier tool output trimmed by <translator> ...]

[Same <n>-character text as message <k> above; removed by <translator>]
```

`<translator>` is the implementation's display name, for example `HDIP Bridge`.

### 5.5 Parameters (informative)

An implementation sets four parameters: the summarize threshold and the recent window (both in
estimated tokens), the tool output trim limit (characters kept at the head and tail) and the minimum
length of a repeated block. Their values are implementation settings and are not part of this
specification; keeping them fixed within a session keeps compaction deterministic (C4).

### 5.6 Compaction modes

| Mode | Who compacts | Use |
|---|---|---|
| `proxy` | the translator, per 5.1 to 5.4 | default for chat and for the `assist` tier |
| `model` | the executor itself, e.g. by editing or pruning its own history through a tool | agents on `light`-tier models whose harness lets them manage context |
| `off` | nobody | debugging and A/B baselines |

In `model` mode the translator leaves history untouched and SHOULD supply the usage meter (4.6) so
the executor can see its context size. Evidence: on a frontier model, replacing self-managed context
with fixed compaction at 90% of the window left task scores statistically unchanged but raised cost
5 to 18% (Freehand, arXiv:2612.02442). For weaker models or plain chat clients that cannot edit their
history, `proxy` mode remains the default.

---

## 6. Cache-aware request rules

Provider prompt caches (and local KV caches) bill or skip only an exact repeated prefix. A translator
that saves 30% of input but breaks the cache can raise cost. A conforming translator:

1. **C1. Stable policy bytes.** The output policy for a given detail level and profile MUST be
   byte-identical across requests.
2. **C2. Append, don't insert.** The policy MUST be appended after the client's own system content,
   and after any existing cache breakpoints (for block-structured system prompts, as a new final
   block), never inserted before them.
3. **C3. No volatile content in prefixes.** The translator MUST NOT add timestamps, request ids,
   counters or random values to system content or to any compacted region.
4. **C4. Deterministic compaction** (section 5.2), so call N and call N+1 share every byte up to the
   newest summary.
5. **C5. Earlier turns are resent exactly as first sent.** Clients resend history in its original
   wording, but the cache holds the translator's rewritten bytes. A translator that rewrites a user
   turn MUST therefore produce the same bytes for that turn on every later call (a deterministic
   rewrite, or one cached by a hash of the original turn), and MUST NOT rewrite an earlier turn in a
   new way. A translator that cannot guarantee this MUST NOT rewrite user turns at all.
6. **C6. Agents' prompts are verbatim.** In the agent profile the translator MUST NOT rewrite user or
   tool content; it may only compact (section 5) and append the agent policy.
7. **C7. Breakpoints (SHOULD).** Where a provider supports explicit cache breakpoints, a translator
   SHOULD keep the client's breakpoints and MAY add one after a newly inserted summary.

### 6.1 Ordering of operations

For each request: (1) compact history, (2) rewrite user turns per C5 (chat profile only), (3) append
the output policy, (4) forward. Measurement (section 9) records estimated input before step 1 and
after step 3.

### 6.2 Endpoints (proxy binding)

A proxy translator exposes the executor's own API shape so that clients only change their base URL.
The reference implementation accepts OpenAI-compatible (`/v1/chat/completions`), Anthropic
(`/v1/messages`) and Ollama (`/api/chat`, `/api/generate`) requests on `http://127.0.0.1:8787`.

### 6.3 Per-request controls

| Control | Header | Path prefix (for clients that cannot set headers) |
|---|---|---|
| Bypass all transformations | `X-HDIP: off` | `/off/...` |
| Detail level | `X-HDIP-Detail: min \| bal \| full` | `/min/...`, `/bal/...`, `/full/...` |
| Compaction mode | `X-HDIP-Compact: proxy \| model \| off` | |
| Executor tier | `X-HDIP-Tier: assist \| light \| auto` | |
| Usage meter | `X-HDIP-Meter: on \| off` | |
| Dialect | `X-HDIP-Dialect: auto \| line \| ascii \| terse \| pseudo` | |
| Tool mode | `X-HDIP-Tools: auto \| json \| search \| code \| search+code` | |

For 0.1, implementations MUST also accept the legacy names `X-Bridge`, `X-Bridge-Detail` and
`X-Bridge-Compact` with the same meanings. The translator MUST strip these headers and the path
prefix before forwarding.

### 6.4 Response report (optional)

A translator MAY add a response header `X-HDIP-Report` whose value is a compact JSON object:
`{"v":"0.1","mode":"chat|agent","detail":"bal","est_in_original":N,"est_in_sent":N,"compacted":{"trimmed":N,"deduped":N,"summarized_messages":N,"summary_cached":bool}}`.
For streamed responses the same object MAY be sent as a trailing log record instead.

---

## 7. Agent profile: the message envelope

When one agent hands work to another (an orchestrator to a subagent, a coding agent to a reviewer, or
two independent agents), the cost is dominated by what the parent pastes into the brief and what the
child writes back. HDIP defines two messages: a **Brief** (parent to child) and a **Report** (child to
parent). Schemas: `schemas/brief.schema.json`, `schemas/report.schema.json`.

### 7.1 Brief

```json
{
  "hdip": "0.1",
  "type": "brief",
  "id": "b-7f3a",
  "parent": "session-or-agent-id",
  "instruction": "⟦FIX⟨failing_login_test⟩|+root_cause|¬change_public_api|LEN≤150w⟧",
  "goal": "Make tests/test_auth.py::test_login pass without changing the public API.",
  "context": [
    {"ref": "file:src/auth/session.py", "why": "token refresh lives here"},
    {"ref": "cmd:pytest tests/test_auth.py -x", "why": "reproduces the failure"},
    {"text": "Failure started after commit 1d54836."}
  ],
  "ruled_out": ["clock skew in CI"],
  "constraints": ["Do not touch migrations/"],
  "deliverable": {"shape": "report", "result_format": "md", "max_tokens": 400},
  "done_when": ["test passes", "no other test newly fails"],
  "budget": {"max_tool_calls": 40, "max_seconds": 600, "detail": "bal"}
}
```

Rules:

- **B1. Reference, don't paste.** Context SHOULD be passed as references the child can open itself
  (`file:`, `url:`, `cmd:`, `mem:`, `msg:`), with a one-line `why`. Inline `text` is for facts the
  child cannot look up. A translator MAY replace an inline paste of an openable file with a reference.
- **B2. Say what is already known.** `ruled_out` lists what the parent already checked, so the child
  does not repeat it.
- **B3. Bound the answer.** `deliverable.max_tokens` is the child's output budget for its report,
  separate from its working budget in `budget`.
- **B4. One goal.** A brief has one goal; several independent goals are several briefs.
- **B5. Rendered form.** When the child is a model that does not parse JSON briefs (for example a
  Claude Code `Task` subagent prompt), the translator sends the brief in rendered form: the goal
  first, then labelled sections (Context, Already ruled out, Constraints, Deliverable, Done when), in
  that order. The JSON stays in the log for audit.

### 7.2 Report

```json
{
  "hdip": "0.1",
  "type": "report",
  "id": "r-91c2",
  "brief": "b-7f3a",
  "status": "done",
  "result": "Refresh used the expiry of the old token. Fixed in session.py:88; test passes.",
  "evidence": [{"ref": "file:src/auth/session.py#L80-L95"}, {"ref": "cmd:pytest tests/test_auth.py", "outcome": "12 passed"}],
  "changes": [{"ref": "file:src/auth/session.py", "summary": "use new token's expiry"}],
  "open_questions": [],
  "confidence": "high",
  "usage": {"in_tokens": 18234, "out_tokens": 211, "tool_calls": 9, "seconds": 74.2, "measured": true}
}
```

Rules:

- **R1. Result first.** `result` states the outcome in at most a few sentences; detail goes in
  `evidence` and `changes` as references.
- **R2. Status is one of** `done`, `partial`, `blocked`, `failed`. `blocked` and `failed` MUST say why
  in `result`.
- **R3. Stay within `deliverable.max_tokens`.** A report over budget is still accepted, and the
  overrun is recorded in measurement.
- **R4. Claims carry evidence.** A claim that something works or was verified SHOULD cite the
  command or file that shows it.

### 7.3 Compact line form

For logs and quick hand-offs, a brief MAY be written as an instruction line with references as
entities and the budget as `X-` fields:

```
⟦FIX⟨failing_login_test⟩|+root_cause|¬change_public_api|LEN≤150w|@file:src/auth/session.py|X-DONE:test_passes|X-TOOLS:40⟧
```

### 7.4 Agents behind a proxy

When an agent (Claude Code, Cursor, a custom agent) talks to its model through an HDIP proxy, the
proxy applies the agent profile automatically: compaction (section 5, in the mode set by 5.6), the
agent policy (4.2) at the executor's tier (4.5), the optional usage meter (4.6), cache rules
(section 6), and no rewriting of prompts (C6). Briefs and reports are produced by the agent or by
an HDIP add-on inside it, not by the proxy.

### 7.5 Agent to tool

Tools are the third surface an agent talks to, after people and other agents. With plain tool
calling, every tool definition is loaded into context on every call and every intermediate result
passes back through it; a large API can cost on the order of a million tokens of definitions alone
(Cloudflare, Code Mode MCP server, 2026). Two remedies are supported by measurement: loading tool
definitions only when needed, and letting capable models act by writing code against typed stubs.
Both are dialect choices in the sense of 3.8: the tool surface is expressed in the form each model
reliably uses.

| Tool mode | Code | What the agent sees |
|---|---|---|
| Native | `json` | all tool definitions; one structured call per step |
| Search | `search` | a search tool and a small core set; full definitions are loaded on demand |
| Code | `code` | typed stubs with return shapes and one execute tool; only the final output returns |
| Search and code | `search+code` | a search over stubs plus the execute tool |

Rules:

- **T1 Deferred loading.** In `search` modes, full definitions are loaded only on request. Search
  results MUST be appended after the cached prefix, never inserted into it, so the prefix stays
  byte-stable (C1 to C5). Below about 10 tools, `search` SHOULD NOT be used.
- **T2 Code facade.** Stubs MUST state argument and return types; small models fail to write working
  code without return shapes. Intermediate results stay in the sandbox. The final output MUST be
  capped, with an explicit truncation marker.
- **T3 Per-model choice.** The tool mode is chosen per model by measurement, like a dialect (3.8):
  `code` is not assigned to a model until it passes a short probe task with typed returns, and `json`
  is the fallback. Code mode helps frontier models on long and parallel chains but has cost more per
  solved task on some smaller and older models. Controlled with `X-HDIP-Tools: auto | json | search |
  code | search+code` (6.3).
- **T4 Crossover.** For one or two calls with small results, native calls SHOULD be used even in `code`
  mode. Code SHOULD be used for many calls, loops, parallel fan-out or large intermediate data.
- **T5 Security.** Credentials MUST stay in bindings outside the sandbox; the sandbox has no network
  access except through those bindings. Discovered tool descriptions and tool results are untrusted
  input (search can be steered by a poisoned description). Sensitive calls require per-call approval
  by the host. An implementation MAY replace personal data with tokens before it reaches the model.
- **T6 Harness hygiene.** Transient failures (timeouts, rate limits) are retried by the harness, not
  by the model. A failed call MAY be removed from context once it is resolved, to stop small models
  repeating it.

Savings from tool modes are reported per 9.5, as cost per solved task.

---

## 8. Latent channel extension (experimental stub)

Text is a lossy, slow channel between two models that share weights. The latent extension (`hdip-l`)
lets two parties running the same open model exchange intermediate representations instead of, or
alongside, text. It is defined here only far enough that experiments produce compatible artefacts;
nothing in it is required for HDIP 0.1 conformance.

### 8.1 Negotiation

Before sending latents, the sender sends an **offer** and the receiver answers with an **accept** or
a **decline**. Schema: `schemas/latent-offer.schema.json`.

```json
{"hdip": "0.1", "type": "latent-offer", "id": "lo-1",
 "model": {"family": "gemma", "name": "gemma4:12b", "weights_sha256": "…", "tokenizer_sha256": "…"},
 "representation": {"kind": "hidden_state", "layer": 24, "dim": 3840, "dtype": "float16", "positions": "last_k", "k": 32},
 "projection": {"name": "lm_head_to_embed", "scope": "within_model", "method": "ridge"}}
```

A receiver MUST decline unless `weights_sha256` and `tokenizer_sha256` match its own, or a
`projection` with `scope: "cross_model"` maps between the two.

- `layer` is one integer, a list of layers, or `"all"`. A `kv_cache` representation uses `"all"` (or a
  list) and also gives `num_layers`, `num_kv_heads`, `head_dim` and `num_positions`.
- `projection` is `null`, a name, or an object `{name, scope, method, from_space, to_space, ref}`.
  `scope: "within_model"` covers alignments inside one model, for example a ridge map from the
  `lm_head` output space back to the input-embedding space for latent "thoughts"; it does not relax the
  hash match.
- `aux` names model-specific side inputs the receiver needs. Example: Gemma per-layer embeddings need
  a token id per position, sent as `aux.ple_ids` with `source: "argmax"` when taken from the argmax of
  each latent vector.

### 8.2 Payload

A latent message is an envelope (section 7) with an added `latent` member: `shape`, `dtype`, `layer`,
`encoding` (`base64` or `file:` reference) and `data`.

### 8.3 Text shadow (required)

Every latent message MUST carry a `shadow`: the instruction line and a plain-language rendering of what
the latent is meant to convey, produced by the sender. Receivers that cannot use the latent fall back
to the shadow. Logs and user-facing views MUST show the shadow. This keeps the transparency principle
(P3) intact even when the channel itself is not human-readable.

### 8.4 Evaluation

A latent experiment reports against a text baseline on the same task set: task success, receiver
input tokens saved, wall-clock time, and the rate at which the shadow and the latent lead to different
outputs (divergence). Results follow section 9.

---

## 9. Measurement and reporting

### 9.1 What is measured

| Quantity | Definition | Source |
|---|---|---|
| Input tokens | prompt tokens billed or processed by the executor | measured from `usage`; else estimated |
| Output tokens | completion tokens | measured; else estimated |
| Time to first token | request sent to first content byte | measured |
| Total time | request sent to last byte | measured |
| Quality | 1 to 5 score from a blinded judge (9.3) | measured |
| Fact recall | share of seeded facts answered correctly after compaction | measured |

Estimated values use `ceil(characters / 4)` and MUST carry `measured: false`.

### 9.2 Kinds of savings

- **Measured saving**: the same request sent both original and translated, to the same executor and
  settings, with both results recorded (a Studio compare, an add-on race, a benchmark run). A measured
  saving MAY be negative and MUST be kept as is.
- **Estimated saving**: from a single translated call, input saving is `est_in_original − est_in_sent`
  and output saving is `out_tokens × (ratio − 1)`, where `ratio` is the latest measured
  original-to-translated output ratio for that model and detail level. Estimated savings are clamped
  at zero and MUST be labelled estimated.
- A measured result for the same request MUST replace its earlier estimate (field `replaces`), not add
  to it.

### 9.3 Quality

- The judge sees the request and both answers in random order, labelled A and B, without knowing which
  was translated, and scores each 1 to 5 for whether it fully does what the request asked. It also
  names what the translated answer is missing, if anything.
- The judge model SHOULD differ from the executor where possible, and its identity is reported.
- A published saving MUST be shown next to the quality of both answers.

### 9.4 Savings event

Every component that measures or estimates a saving emits a savings event
(`schemas/savings-event.schema.json`), which the reference implementation aggregates into its
Impact view:

```json
{"hdip": "0.1", "id": "e-55", "source": "studio", "measured": true,
 "model": "gemma4:12b-it-qat", "detail": "bal", "label": "Studio compare",
 "tokens_saved": 928, "seconds_saved": 19.8,
 "quality": {"original": 5, "translated": 2, "judge": "gemma4:12b-it-qat"}}
```

`source` is one of `proxy`, `studio`, `extension`, `agent`, `bench`.

### 9.5 Benchmark protocol

A benchmark result that is published (on the site, in a deck, in a paper) MUST state: executor model
and quantization, hardware for local models, temperature, detail level, number of prompts and runs,
whether values are medians or means, quality scores for both arms, and the date. Score, cost and
time MUST be reported together for every setting, results MUST be broken down by executor tier
(4.5) and by dialect (3.8), token counts MUST use each executor's own tokenizer, timing comparisons SHOULD come from runs on the same machine, and settings where HDIP lost
MUST be published alongside those where it won. The reference benchmark uses temperature 0 and the
same executor for both arms, and reports medians with paired confidence intervals.

For agent and tool benchmarks, results MUST also be reported as cost per solved task, not only per
task, with cost taken from the provider's billed usage including its cache split. Arms SHOULD run in
counterbalanced order, and an A/A run (the same arm twice) SHOULD be reported as the noise floor.
These rules follow a cross-provider study in which moving a cache breakpoint made the same runs 3.4
times cheaper, run order changed one configuration's cost 1.75 to 3.82 times, and a code mode that
cost 54% more per task cost 101% more per solved task (Reischl and Feurer, arXiv:2612.15434).

---

## 10. Conformance

| Level | Name | Requires |
|---|---|---|
| L1 | Reader | Parse and render instruction lines (section 3), preserving unknown fields. |
| L2 | Optimizer | L1, plus output policy and budgets (section 4), including the quality floor rules. |
| L3 | Translator | L2, plus compaction (section 5), cache rules (section 6), per-request controls, and savings events (section 9). |
| L4 | Agent | L3, plus briefs and reports (section 7). |
| L-ext | Latent | Section 8, alongside any level. |

The reference implementation targets L3 in 0.1, with L4 under construction.
The test vectors in `examples/` and the reference reader in `reference/hdip_line.py` define the
expected behaviour of L1.

---

## 11. Versioning

- The version string is `MAJOR.MINOR`. Every envelope and event carries it in `hdip`.
- Within a major version, additions are backward compatible: readers MUST ignore unknown JSON members
  and preserve unknown line fields.
- 0.x versions may change incompatibly between minors; changes are listed in `CHANGELOG.md`.

## 12. Security and privacy

- A translator handles the full text of every request. A local translator SHOULD bind to loopback only
  and refuse browser requests from other origins on its management endpoints.
- Summaries and caches contain conversation content and MUST be stored with the same protection as the
  conversation (in the reference implementation, under the user's own `~/.tbridge`).
- API keys are forwarded to the executor and MUST NOT be logged.
- Compaction markers and policies MUST NOT contain instructions beyond the ones defined here, so that a
  translator cannot be used to inject behaviour the user did not choose.

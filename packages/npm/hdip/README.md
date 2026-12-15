# @hdip/core

Helpers for **HDIP** (High Density Instruction Protocol) 0.1 instruction lines. Early alpha. Install: `npm install @hdip/core`.

```js
const { toUnicode, toAscii } = require('@hdip/core');
toUnicode('[[SUMM<report>|LEN<=5•|!jargon]]'); // '⟦SUMM⟨report⟩|LEN≤5•|¬jargon⟧'
```

Spec and docs: https://hdip.ai

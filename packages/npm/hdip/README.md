# hdip

Helpers for **HDIP** (High Density Instruction Protocol) 0.1 instruction lines. Early alpha.

```js
const { toUnicode, toAscii } = require('hdip');
toUnicode('[[SUMM<report>|LEN<=5•|!jargon]]'); // '⟦SUMM⟨report⟩|LEN≤5•|¬jargon⟧'
```

Spec and docs: https://hdip.ai

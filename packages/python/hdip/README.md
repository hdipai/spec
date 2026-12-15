# hdip

Reference reader for **HDIP** (High Density Instruction Protocol) 0.1 instruction lines. Pure Python, no dependencies.

```python
import hdip
ins = hdip.parse("[[SUMM<quarterly_report>|FMT:•list|LEN<=5•|LANG:en]]")
print(hdip.write(ins))   # canonical line
print(hdip.render(ins))  # plain-language directives
```

Early alpha. Spec and docs: https://hdip.ai

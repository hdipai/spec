"""Reference reader for HDIP 0.1 instruction lines (spec section 3). Stdlib only.

    parse(line)            -> Instruction
    write(instr, ascii=False) -> canonical line
    render(instr)          -> plain-language directives (the rendered wire form)

Conformance level L1: unknown fields are preserved and written back verbatim.
"""
from dataclasses import dataclass, field
import re

OPCODES = {
    "GEN": "Generate", "SUMM": "Summarize", "EXPL": "Explain", "ENUM": "List", "CMP": "Compare",
    "ANLZ": "Analyze", "FIX": "Fix", "PLAN": "Plan", "XLAT": "Translate", "XFRM": "Convert",
    "EXTR": "Extract", "CLS": "Classify", "RETR": "Find", "REC": "Recommend", "EDIT": "Edit",
    "BUILD": "Build", "CALC": "Calculate", "TEST": "Check", "ANS": "Answer", "ACT": "Do", "?OP": None,
}
FORMATS = {"•list": "bullet points", "list": "a numbered list", "tbl": "a table", "json": "JSON",
           "md": "Markdown", "csv": "CSV", "yaml": "YAML", "code": "code", "steps": "steps",
           "para": "paragraphs", "email": "an email", "letter": "a letter", "essay": "an essay",
           "report": "a report", "blog": "a blog post", "web": "a web page", "deck": "slides",
           "tweet": "a tweet", "poem": "a poem", "haiku": "a haiku"}
TONES = {"frm": "formal", "cas": "casual", "frnd": "friendly", "pro": "professional", "terse": "terse",
         "hum": "humorous", "pers": "persuasive", "tech": "technical", "simple": "simple", "warm": "warm",
         "acad": "academic", "play": "playful", "pol": "polite", "conf": "confident", "emp": "empathetic",
         "enth": "enthusiastic", "neut": "neutral", "ser": "serious", "up": "upbeat", "calm": "calm"}
LANGS = {"en": "English", "es": "Spanish", "fr": "French", "de": "German", "it": "Italian", "pt": "Portuguese",
         "hi": "Hindi", "bn": "Bengali", "ja": "Japanese", "zh": "Chinese", "ko": "Korean", "ar": "Arabic",
         "ru": "Russian", "nl": "Dutch", "tr": "Turkish", "ur": "Urdu", "ta": "Tamil", "id": "Indonesian",
         "vi": "Vietnamese", "pl": "Polish", "sw": "Swahili"}
UNITS = {"w": "words", "s": "sentences", "¶": "paragraphs", "•": "bullet points", "ln": "lines", "pg": "pages",
         "ch": "characters", "sl": "slides", "tw": "tweets", "n": "items", "tok": "tokens"}
CMP_ASCII = {"<=": "≤", ">=": "≥", "~": "≈"}
CMP_WORDS = {"≤": "at most", "≥": "at least", "≈": "about", "=": "exactly"}
DETAILS = ("min", "bal", "full")

_LEN = re.compile(r"^(LEN|N)(≤|≥|≈|=|<=|>=|~)(\d+)(.*)$")
_HEAD = re.compile(r"^([A-Z]{2,5}|\?OP)(?:[⟨<](.*)[⟩>])?$", re.S)


class ParseError(ValueError):
    pass


@dataclass
class Instruction:
    op: str
    obj: str | None = None
    fields: list = field(default_factory=list)  # [(kind, value)] in canonical order

    def get(self, kind):
        return [v for k, v in self.fields if k == kind]


def _split(body):
    """Split on unescaped '|', unescaping \\| \\⟧ \\] \\\\ in each part."""
    parts, cur, i = [], [], 0
    while i < len(body):
        c = body[i]
        if c == "\\" and i + 1 < len(body) and body[i + 1] in "|⟧]\\":
            cur.append(body[i + 1])
            i += 2
            continue
        if c == "|":
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(c)
        i += 1
    parts.append("".join(cur))
    return [p.strip() for p in parts if p.strip()]


def _esc(s, ascii=False):
    s = s.replace("\\", "\\\\").replace("|", "\\|").replace("⟧", "\\⟧")
    return s.replace("]", "\\]") if ascii else s


def _body(line):
    s = line.strip()
    if s.startswith("⟦"):
        close, s = "⟧", s[1:]
    elif s.startswith("[["):
        close, s = "]]", s[2:]
    else:
        raise ParseError("an instruction line starts with ⟦ or [[")
    # Find the first unescaped close.
    i = 0
    while i < len(s):
        if s[i] == "\\":
            i += 2
            continue
        if s.startswith(close, i):
            return s[:i]
        i += 1
    raise ParseError(f"missing closing {close}")


def _field(p):
    m = _LEN.match(p)
    if m:
        cmp = CMP_ASCII.get(m.group(2), m.group(2))
        return ("len" if m.group(1) == "LEN" else "count", f"{m.group(1)}{cmp}{m.group(3)}{m.group(4)}")
    for prefix, kind in (("RE:", "topic"), ("FMT:", "fmt"), ("TONE:", "tone"), ("AUD:", "aud"),
                         ("LANG:", "lang"), ("ONLY:", "only"), ("LEN:", "len")):
        if p.startswith(prefix):
            return (kind, p if kind == "len" else p[len(prefix):])
    if p.startswith("D:") and p[2:] in DETAILS:
        return ("detail", p[2:])
    if p.startswith("@"):
        return ("ent", p)
    if p.startswith("¬") or p.startswith("!"):
        return ("mustnot", p[1:])
    if p.startswith("+"):
        return ("must", p[1:])
    if re.match(r"^X-[A-Z0-9-]+:", p):
        return ("ext", p)
    return ("free", p)


ORDER = ["topic", "fmt", "constraint", "tone", "aud", "lang", "detail", "ent", "ext"]
CONSTRAINTS = {"must", "mustnot", "only", "len", "count", "free"}


def _rank(kind):
    return ORDER.index("constraint" if kind in CONSTRAINTS else kind)


def parse(line):
    parts = _split(_body(line))
    if not parts:
        raise ParseError("empty instruction line")
    m = _HEAD.match(parts[0])
    if not m:
        raise ParseError(f"the line must begin with an opcode, got {parts[0]!r}")
    op, obj = m.group(1), m.group(2)
    if obj in ("∅", ""):
        obj = None
    fields = [_field(p) for p in parts[1:]]
    # Stable sort into canonical order; constraints keep their source order.
    fields = [f for _, f in sorted(enumerate(fields), key=lambda x: (_rank(x[1][0]), x[0]))]
    return Instruction(op, obj, fields)


def write(ins, ascii=False):
    o, c, lt, gt, neg = ("[[", "]]", "<", ">", "!") if ascii else ("⟦", "⟧", "⟨", "⟩", "¬")
    parts = [f"{ins.op}{lt}{_esc(ins.obj, ascii) if ins.obj else '∅'}{gt}"]
    for kind, v in ins.fields:
        if kind in ("len", "count") and ascii:
            v = v.replace("≤", "<=").replace("≥", ">=").replace("≈", "~")
        parts.append({
            "topic": "RE:", "fmt": "FMT:", "tone": "TONE:", "aud": "AUD:", "lang": "LANG:", "only": "ONLY:",
            "detail": "D:", "must": "+", "mustnot": neg,
        }.get(kind, "") + _esc(v, ascii))
    return o + "|".join(parts) + c


def _words(s):
    return s.replace("_", " ")


def _len_words(v):
    m = _LEN.match(v)
    if not m:
        return _words(v.split(":", 1)[-1])
    unit = UNITS.get(m.group(4) or "n", m.group(4))
    return f"{CMP_WORDS[CMP_ASCII.get(m.group(2), m.group(2))]} {m.group(3)} {unit}"


def render(ins):
    """The rendered wire form: one plain directive per field."""
    verb = OPCODES.get(ins.op)
    head = (f"{verb} {_words(ins.obj)}." if ins.obj else f"{verb}.") if verb else (
        f"Task: {_words(ins.obj)}." if ins.obj else "")
    out = [head] if head else []
    ents = []
    for kind, v in ins.fields:
        if kind == "topic":
            out.append(f"Topic: {_words(v)}.")
        elif kind == "fmt":
            out.append(f"Format: {FORMATS.get(v, _words(v))}.")
        elif kind in ("len", "count"):
            out.append(f"Length: {_len_words(v)}.")
        elif kind == "must":
            out.append(f"Required: {_words(v)}.")
        elif kind == "mustnot":
            out.append(f"Avoid: {_words(v)}.")
        elif kind == "only":
            out.append(f"Output only {_words(v)}.")
        elif kind == "tone":
            out.append(f"Tone: {TONES.get(v, _words(v))}.")
        elif kind == "aud":
            out.append(f"Audience: {_words(v)}.")
        elif kind == "lang":
            out.append(f"Respond in {LANGS.get(v.split('-')[0], v)}.")
        elif kind == "detail":
            out.append(f"Detail level: {dict(min='minimal', bal='balanced', full='thorough')[v]}.")
        elif kind == "ent":
            ents += [_words(e.lstrip("@")) for e in v.split(",")]
        elif kind == "free":
            t = _words(v)
            out.append(f"{t[:1].upper()}{t[1:]}.")
        # "ext" fields are preserved in the line and left out of the rendered form (spec 3.2).
    if ents:
        out.append("Named: " + ", ".join(ents) + ".")
    return " ".join(out)


if __name__ == "__main__":
    import sys
    for ln in sys.argv[1:] or [sys.stdin.read()]:
        i = parse(ln)
        print(write(i))
        print(render(i))

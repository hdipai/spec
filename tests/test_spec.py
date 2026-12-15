"""HDIP 0.1 conformance checks: instruction-line vectors (L1) and example envelopes against the schemas.

Run from the repo root:  python -m unittest discover -s spec/tests
"""
import json
import sys
import unittest
from pathlib import Path

SPEC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SPEC / "reference"))
import hdip_line as H  # noqa: E402


def check(schema, obj, path="$"):
    """A small JSON Schema subset validator (type, const, enum, required, properties, items, oneOf,
    minimum, maximum, minLength, pattern), enough for the HDIP schemas without a dependency."""
    import re
    errs = []
    t = schema.get("type")
    types = {"object": dict, "array": list, "string": str, "integer": int, "number": (int, float),
             "boolean": bool, "null": type(None)}
    if t:
        ok = any(isinstance(obj, types[x]) and not (x in ("integer", "number") and isinstance(obj, bool))
                 for x in (t if isinstance(t, list) else [t]))
        if not ok:
            return [f"{path}: expected {t}"]
    if "const" in schema and obj != schema["const"]:
        errs.append(f"{path}: expected {schema['const']!r}")
    if "enum" in schema and obj not in schema["enum"]:
        errs.append(f"{path}: {obj!r} not in {schema['enum']}")
    if isinstance(obj, str):
        if len(obj) < schema.get("minLength", 0):
            errs.append(f"{path}: too short")
        if "pattern" in schema and not re.search(schema["pattern"], obj):
            errs.append(f"{path}: does not match {schema['pattern']}")
    if isinstance(obj, (int, float)) and not isinstance(obj, bool):
        if "minimum" in schema and obj < schema["minimum"]:
            errs.append(f"{path}: below minimum")
        if "maximum" in schema and obj > schema["maximum"]:
            errs.append(f"{path}: above maximum")
    if isinstance(obj, dict):
        errs += [f"{path}: missing {k}" for k in schema.get("required", []) if k not in obj]
        for k, sub in schema.get("properties", {}).items():
            if k in obj:
                errs += check(sub, obj[k], f"{path}.{k}")
    if isinstance(obj, list) and "items" in schema:
        for i, x in enumerate(obj):
            errs += check(schema["items"], x, f"{path}[{i}]")
    if "oneOf" in schema:
        n = sum(1 for s in schema["oneOf"] if not check(s, obj, path))
        if n != 1:
            errs.append(f"{path}: matches {n} of oneOf")
    return errs


class Lines(unittest.TestCase):
    cases = json.loads((SPEC / "examples" / "lines.json").read_text(encoding="utf-8"))["cases"]

    def test_vectors(self):
        for c in self.cases:
            with self.subTest(line=c["line"]):
                if c.get("error"):
                    with self.assertRaises(H.ParseError):
                        H.parse(c["line"])
                    continue
                ins = H.parse(c["line"])
                self.assertEqual(H.write(ins), c["canonical"])
                self.assertEqual(H.write(ins, ascii=True), c["ascii"])
                self.assertEqual(H.render(ins), c["rendered"])

    def test_round_trip(self):
        for c in self.cases:
            if c.get("error"):
                continue
            with self.subTest(line=c["line"]):
                ins = H.parse(c["line"])
                self.assertEqual(H.parse(H.write(ins)), ins)
                self.assertEqual(H.parse(H.write(ins, ascii=True)), ins)

    def test_unknown_fields_preserved(self):
        ins = H.parse("⟦GEN⟨x⟩|FUTURE:thing|X-NEW:1⟧")
        self.assertIn("FUTURE:thing", H.write(ins))
        self.assertIn("X-NEW:1", H.write(ins))
        self.assertNotIn("X-NEW", H.render(ins))


class Envelopes(unittest.TestCase):
    def test_examples_match_schemas(self):
        for ex, sc in (("brief", "brief"), ("report", "report"), ("latent-offer", "latent-offer"),
                       ("savings-event", "savings-event")):
            with self.subTest(example=ex):
                schema = json.loads((SPEC / "schemas" / f"{sc}.schema.json").read_text(encoding="utf-8"))
                obj = json.loads((SPEC / "examples" / f"{ex}.json").read_text(encoding="utf-8"))
                self.assertEqual(check(schema, obj), [])

    def test_brief_instruction_parses(self):
        b = json.loads((SPEC / "examples" / "brief.json").read_text(encoding="utf-8"))
        self.assertEqual(H.parse(b["instruction"]).op, "FIX")

    def test_schema_rejects_bad_report(self):
        schema = json.loads((SPEC / "schemas" / "report.schema.json").read_text(encoding="utf-8"))
        self.assertTrue(check(schema, {"hdip": "0.1", "type": "report", "id": "r", "brief": "b",
                                       "status": "finished", "result": "x"}))


if __name__ == "__main__":
    unittest.main()

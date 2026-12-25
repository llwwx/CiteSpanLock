"""Check declared citation provenance against exact original text."""


def index(rows, key):
    if not isinstance(rows, list):
        raise ValueError("expected list")
    out = {}
    for r in rows:
        if not isinstance(r, dict) or not isinstance(r.get("id"), str) or not r["id"]:
            raise ValueError("nonempty record ID required")
        k = key(r)
        if k in out:
            raise ValueError("duplicate record identity")
        out[k] = r
    return out


def bounds(r, n):
    a, z = r["start"], r["end"]
    return type(a) is int and type(z) is int and 0 <= a < z <= n


def slice_text(text, r, unit):
    data = text.encode("utf-8") if unit == "utf8_byte" else text
    if not bounds(r, len(data)):
        return None
    part = data[r["start"] : r["end"]]
    if isinstance(part, bytes):
        try:
            return part.decode("utf-8")
        except UnicodeDecodeError:
            return None
    return part


def _unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key: {key}")
        obj[key] = value
    return obj


def _finite_number(token):
    import math

    value = float(token)
    if not math.isfinite(value):
        raise ValueError("nonfinite JSON number")
    return value


def _read_json(text):
    import json

    return json.loads(
        text,
        object_pairs_hook=_unique_object,
        parse_constant=_finite_number,
        parse_float=_finite_number,
    )


def audit(b):
    if not isinstance(b, dict):
        raise ValueError("JSON object required")
    unit = b.get("offset_unit", "codepoint")
    if unit not in ("codepoint", "utf8_byte"):
        raise ValueError("unknown offset unit")
    docs = index(b["documents"], lambda r: (r["id"], r["revision"]))
    chunks = index(b["chunks"], lambda r: r["id"])
    cites = index(b["citations"], lambda r: r["id"])
    if not cites:
        raise ValueError("no citations to audit")
    retrieved = b["retrieved"]
    if not isinstance(retrieved, list) or not all(isinstance(x, str) for x in retrieved):
        raise ValueError("retrieved must contain chunk IDs")
    for key, x in docs.items():
        if not all(isinstance(s, str) and s for s in key) or not isinstance(x["text"], str):
            raise ValueError("invalid doc record")
    for k, c in chunks.items():
        d = docs.get((c["doc"], c["revision"]))
        if not d or slice_text(d["text"], c, unit) is None:
            raise ValueError("invalid chunk or character boundary " + str(k))
        if "text" in c and c["text"] != slice_text(d["text"], c, unit):
            raise ValueError("chunk text does not match source " + str(k))
    if any(k not in chunks for k in retrieved):
        raise ValueError("unknown retrieved chunk")
    rows = []
    for key, c in cites.items():
        if not all(
            isinstance(c.get(k), str) and c[k] for k in ("chunk", "doc", "revision")
        ) or not isinstance(c.get("quote"), str):
            raise ValueError("invalid citation record")
        issues = []
        ch = chunks.get(c["chunk"])
        doc = docs.get((c["doc"], c["revision"]))
        if not ch:
            issues.append("unknown_chunk")
        elif (ch["doc"], ch["revision"]) != (c["doc"], c["revision"]):
            issues.append("chunk_revision_mismatch")
        if c["chunk"] not in retrieved:
            issues.append("not_retrieved")
        if not doc:
            issues.append("unknown_document_revision")
        elif slice_text(doc["text"], c, unit) is None:
            issues.append("invalid_span")
        else:
            if slice_text(doc["text"], c, unit) != c["quote"]:
                issues.append("quote_mismatch")
            if ch and not (ch["start"] <= c["start"] < c["end"] <= ch["end"]):
                issues.append("outside_chunk")
        rows.append({"citation": key, "chunk": c["chunk"], "issues": issues})
    return {
        "pass": all(not x["issues"] for x in rows),
        "citations": rows,
        "offset_unit": unit,
    }


__version__ = "0.2.1"


def main(argv=None):
    import argparse
    import json
    import sys
    from pathlib import Path

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--version", action="version", version=f"citespanlock {__version__}")
    output = p.add_mutually_exclusive_group()
    output.add_argument("--summary", action="store_true", help="Print a one-line verdict")
    output.add_argument("--json", action="store_true", help="Print the full JSON report (default)")
    p.add_argument("bundle", type=Path)
    a = p.parse_args(argv)
    try:
        if a.bundle.stat().st_size > 16_000_000:
            raise ValueError("input exceeds 16 MB")
        b = _read_json(a.bundle.read_text(encoding="utf-8"))
        r = audit(b)
        if a.summary:
            verdict = "PASS" if r["pass"] else "REVIEW"
            print(
                f"{verdict}  citations={len(r['citations'])}  issues={sum(len(c['issues']) for c in r['citations'])}"
            )
        else:
            print(json.dumps(r, indent=2, ensure_ascii=True, allow_nan=False))
        return 0 if r["pass"] else 1
    except (
        ValueError,
        KeyError,
        TypeError,
        OSError,
        ImportError,
        OverflowError,
        AttributeError,
        IndexError,
        ArithmeticError,
        RecursionError,
    ) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

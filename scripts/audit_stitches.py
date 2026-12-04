#!/usr/bin/env python3
"""Check an explicit stitch ledger. Arithmetic only, not a crochet simulator."""
import argparse
import json
import sys
from pathlib import Path

RATES = {
    "sc": (1, 1), "hdc": (1, 1), "dc": (1, 1), "tr": (1, 1),
    "inc": (1, 2), "dec": (2, 1), "chain": (0, 1), "skip": (1, 0),
    "start_sc": (0, 1), "turn_chain": (0, 0), "join_slip": (0, 0),
    "slip_stitch": (1, 1),
}

def integer(x, label):
    if type(x) is not int or x < 0:
        raise ValueError(f"{label} must be a nonnegative integer")
    return x

def operations(items, depth=0):
    if not isinstance(items, list) or depth > 8:
        raise ValueError("operations must be a list with nesting <= 8")
    used = made = 0
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("operation must be an object")
        if "repeat" in item:
            times = integer(item["repeat"], "repeat")
            if not times or "op" in item:
                raise ValueError("repeat must be positive and cannot also specify op")
            a, b = operations(item["steps"], depth + 1)
        else:
            op = item.get("op")
            if op not in RATES:
                raise ValueError(f"unknown operation: {op}")
            a, b = RATES[op]
            times = integer(item.get("count", 1), "count")
        used += times * a
        made += times * b
    return used, made

def audit(data):
    rows = data.get("rows")
    if not isinstance(rows, list) or not rows:
        raise ValueError("provide at least one row")
    results = {}
    for row in rows:
        ident = row["id"]
        if not isinstance(ident, str) or not ident or ident in results:
            raise ValueError(f"empty or duplicate row id: {ident}")
        before = integer(row["input"], f"{ident} input")
        expected = integer(row["expected"], f"{ident} expected")
        parent = row.get("from")
        if parent is not None:
            if parent not in results or results[parent]["output"] != before:
                raise ValueError(f"{ident}: input does not match earlier row {parent}")
        used, made = operations(row["steps"])
        if used != before or made != expected:
            raise ValueError(f"{ident}: consumed {used}/{before}; produced {made}/{expected}")
        results[ident] = {"input": before, "output": made}
    anchors = []
    for item in data.get("anchors", []):
        total = results[item["row"]]["output"]
        a, b = item["first"], item["second"]
        if len(a) != 2 or len(b) != 2:
            raise ValueError("anchor ranges need [start,end]")
        for value in a + b:
            integer(value, "anchor index")
        if not (1 <= a[0] <= a[1] <= total and 1 <= b[0] <= b[1] <= total):
            raise ValueError("anchor out of range; wraparound ranges must be split manually")
        offset = integer(item["offset"], "offset")
        if not 0 < offset < total or a[1] - a[0] != b[1] - b[0]:
            raise ValueError("invalid anchor offset or unequal widths")
        if set(range(a[0], a[1]+1)) & set(range(b[0], b[1]+1)):
            raise ValueError("anchor ranges overlap")
        if any((y-x) % total != offset for x,y in zip(range(a[0],a[1]+1), range(b[0],b[1]+1))):
            raise ValueError("anchor ranges do not have the declared offset")
        if item.get("opposite") is True and 2 * offset != total:
            raise ValueError("opposite anchors must be half a round apart")
        anchors.append({"row": item["row"], "offset": offset})
    joins = []
    for item in data.get("joins", []):
        if item.get("topology") != "shared-edges-removed":
            raise ValueError("unsupported join topology; check connection path manually")
        base = integer(item["base"], "join base")
        made, shared_total = base, 0
        for part in item["parts"]:
            n = integer(part["stitches"], "part stitches")
            shared = integer(part["shared"], "shared stitches")
            count = integer(part.get("count",1), "part count")
            if shared > n or not count:
                raise ValueError("invalid part/shared edge")
            made += count * (n - 2*shared)
            shared_total += count*shared
        if shared_total > base or made != integer(item["expected"], "join expected"):
            raise ValueError("join count mismatch or base shared edges overlap in count")
        joins.append({"output": made, "topology_requires_manual_review": True})
    return {"status":"arithmetic_passed", "rows":results, "anchors":anchors, "joins":joins,
            "limitations":"Does not verify ledger transcription, physical shape, stitch placement, gauge or fit."}

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("ledger", type=Path)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    try:
        result = audit(json.loads(args.ledger.read_text(encoding="utf-8")))
        text = json.dumps(result, ensure_ascii=False, indent=2)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(text + "\n", encoding="utf-8")
        print(text)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(f"audit failed: {exc}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())

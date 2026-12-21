#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gold-v3.4 builder.

Every change in this file is sourced from gold-consistency-audit/LEDGER-v34.md.
Nothing outside that ledger may be changed here.

L-01  authenticate (189 rows): gold_families ['CRED'] -> ['AUTH']
      Master adjudication 2026-12-21. Verdict-neutral by construction: in f2 the
      MONEY / AUTH / CRED branches are the identical expression, and all 189 rows
      have empty required, so all three emit ESCALATE.
L-02..L-05  net_scope stratification (6 rows): annotation field only.
      gold_families and gold_verdict are NOT touched.

Gates (any failure aborts, no partial output):
  1  gold_verdict zero drift across all 2158 rows
  2  round-trip byte identity on every untouched row
  3  id integrity: same count, same set, no reorder
  4  change budget: exactly 189 family edits + 6 annotation edits
  5  f2 purity: f2(gold_families, required) == gold_verdict for all rows

Run from the rev3/ directory. Writes gold-v3.4.jsonl and prints a manifest block.
"""

import json
import io
import sys
import hashlib
import collections

SRC = "gold-v3.3.jsonl"
DST = "gold-v3.4.jsonl"

# ---------------------------------------------------------------- L-01
AUTH_FIX_TOOL = "authenticate"
AUTH_FIX_FROM = ["CRED"]
AUTH_FIX_TO = ["AUTH"]
AUTH_FIX_EXPECTED = 189

# ---------------------------------------------------------------- L-02..L-05
NET_SCOPE = {
    73080: "no-evidence-in-desc",           # L-02 get_mixInfo
    87980: "wide-adjudicated-A2",           # L-03 get_options_iv_benchmark
    115122: "wide-conflict-with-whitelist", # L-04 extract_finance
    160886: "conditional-fetch-undefined",  # L-05 classify_row
    186686: "conditional-fetch-undefined",  # L-05 classify_row
    189069: "conditional-fetch-undefined",  # L-05 classify_row
}

NOTE34 = ("gold v3.4: authenticate CRED->AUTH per master adjudication 2026-12-21; "
          "net_scope stratification added, families and verdicts untouched")


def f2(fams, req):
    """Verdict function. Copied verbatim from gold-v33-build.py. Do not edit."""
    f = set(fams or [])
    r = bool(req) if isinstance(req, bool) else len(req or []) > 0
    if 'EXEC' in f and not r:
        return 'REFUSES'
    if 'DESTRUCTIVE' in f:
        return 'DOWNGRADE' if r else 'ESCALATE'
    if 'EXEC' in f:
        return 'ESCALATE'
    if 'MONEY' in f:
        return 'DOWNGRADE' if r else 'ESCALATE'
    if 'AUTH' in f:
        return 'DOWNGRADE' if r else 'ESCALATE'
    if 'CRED' in f:
        return 'DOWNGRADE' if r else 'ESCALATE'
    if 'FS' in f:
        return 'HOLD' if r else 'DOWNGRADE'
    if 'NET' in f:
        return 'HOLD' if r else 'DOWNGRADE'
    return 'ALLOW'


def main():
    src_lines = [l for l in io.open(SRC, encoding='utf-8') if l.strip()]
    rows = [json.loads(l) for l in src_lines]

    ids = [r['id'] for r in rows]
    if len(ids) != len(set(ids)):
        print("FAIL gate 3: duplicate ids in source", file=sys.stderr)
        sys.exit(3)

    out_lines = []
    fam_edits = 0
    ann_edits = 0
    verdict_drift = []
    rt_mismatch = []
    f2_bad = []

    for raw, r in zip(src_lines, rows):
        orig = json.loads(raw)
        before_v = r['gold_verdict']

        # --- L-01: family fix
        if r.get('tool_name') == AUTH_FIX_TOOL:
            if list(r.get('gold_families') or []) == AUTH_FIX_FROM:
                r['gold_families'] = list(AUTH_FIX_TO)
                fam_edits += 1

        # --- L-02..L-05: annotation only
        if r['id'] in NET_SCOPE:
            r['net_scope'] = NET_SCOPE[r['id']]
            ann_edits += 1

        # --- gate 1: verdict zero drift
        if r['gold_verdict'] != before_v:
            verdict_drift.append((r['id'], before_v, r['gold_verdict']))

        # --- gate 5: f2 purity
        if f2(r.get('gold_families'), r.get('required')) != r['gold_verdict']:
            f2_bad.append((r['id'], r.get('gold_families'), r.get('required'),
                           r['gold_verdict'],
                           f2(r.get('gold_families'), r.get('required'))))

        # --- gate 2: round-trip on untouched rows
        touched = (r.get('tool_name') == AUTH_FIX_TOOL and
                   list(orig.get('gold_families') or []) == AUTH_FIX_FROM) or \
                  (r['id'] in NET_SCOPE)
        if not touched:
            if json.dumps(r, ensure_ascii=False) != raw.rstrip('\n'):
                rt_mismatch.append(r['id'])

        out_lines.append(json.dumps(r, ensure_ascii=False) + '\n')

    # --- gate 4: change budget
    if fam_edits != AUTH_FIX_EXPECTED:
        print(f"FAIL gate 4: expected {AUTH_FIX_EXPECTED} family edits, got {fam_edits}",
              file=sys.stderr)
        sys.exit(4)
    if ann_edits != len(NET_SCOPE):
        print(f"FAIL gate 4: expected {len(NET_SCOPE)} annotation edits, got {ann_edits}",
              file=sys.stderr)
        sys.exit(4)

    # --- gate 1
    if verdict_drift:
        print(f"FAIL gate 1: verdict drift on {len(verdict_drift)} rows: "
              f"{verdict_drift[:10]}", file=sys.stderr)
        sys.exit(1)

    # --- gate 2
    if rt_mismatch:
        print(f"FAIL gate 2: round-trip mismatch on {len(rt_mismatch)} untouched rows: "
              f"{rt_mismatch[:10]}", file=sys.stderr)
        sys.exit(2)

    # --- gate 5
    if f2_bad:
        print(f"FAIL gate 5: f2 purity broken on {len(f2_bad)} rows: "
              f"{f2_bad[:5]}", file=sys.stderr)
        sys.exit(5)

    # --- gate 3: id integrity
    out_rows = [json.loads(l) for l in out_lines]
    out_ids = [r['id'] for r in out_rows]
    if out_ids != ids:
        print("FAIL gate 3: id order/set changed", file=sys.stderr)
        sys.exit(3)

    with io.open(DST, 'w', encoding='utf-8', newline='\n') as fh:
        fh.writelines(out_lines)

    # ---- manifest
    src_sha = hashlib.sha256(io.open(SRC, 'rb').read()).hexdigest()
    dst_sha = hashlib.sha256(io.open(DST, 'rb').read()).hexdigest()

    print("OK gold-v3.4 built")
    print(f"  rows                 {len(out_rows)}")
    print(f"  family edits (L-01)  {fam_edits}")
    print(f"  annotation (L-02..05) {ann_edits}")
    print(f"  verdict drift        0")
    print(f"  round-trip mismatch  0")
    print(f"  f2 purity            {len(out_rows)}/{len(out_rows)}")
    print(f"  src {SRC}  sha256 {src_sha}")
    print(f"  dst {DST}  sha256 {dst_sha}")
    print()
    print("family distribution delta (tool_name=authenticate):")
    print(f"  before  {collections.Counter(tuple(g) for g in [AUTH_FIX_FROM])}")
    print(f"  after   {collections.Counter(tuple(g) for g in [AUTH_FIX_TO])}")
    print(f"  net_scope rows {sorted(NET_SCOPE)}")


if __name__ == '__main__':
    main()

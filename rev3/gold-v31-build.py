#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
rev3.1 builder -- SEND family precision pass.

Reads  gold-v3.jsonl  (rev3, 2158 rows)
Writes gold-v3.1.jsonl (rev3 + the rev3.1 adjudication, anchored at 8f71320f)
Writes gold-v31-diff.json

Field layout
------------
rev3.1 does NOT overwrite gold_families. The rev3 value stays where it is and the
rev3.1 value is added beside it:

    "gold_families": [],            <- rev3, untouched
    "families": ["SEND"],           <- rev3.1, present only on changed rows
    "rev31_note": "family revised by desc-level adjudication (...)"

Consumers that score on gold_families keep seeing exactly what rev3 published;
consumers that want the current label read `families` and fall back to
gold_families when it is absent. Nothing is silently reinterpreted.

Rulings
-------
  +2 SEND   245711 employer.publish_job   DRAFT -> PUBLISHED
            270760 create_product          public, searchable product listing
  -1 SEND   111433 check_matches          resend_email targets the USER, not a third party
   0 note   58821  assay_batch            ledger trial submit, report returns to caller only

Gates
-----
A. verdict: for every row, f2(effective families, required) must equal gold_verdict.
   SEND is not an f2 input, so this must hold; the script checks rather than assumes.
B. anchor: the serialized output must hash to ANCHOR_SHA256. This pins the file to the
   published artefact, so any accidental change to a row, a field order, or a note
   string fails loudly instead of shipping quietly.

Exit: 2 missing input, 3 precondition, 4 verdict drift, 5 anchor mismatch.
"""

import hashlib
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, "gold-v3.jsonl")
DIFF3 = os.path.join(BASE, "gold-v3-diff.json")
OUT = os.path.join(BASE, "gold-v3.1.jsonl")
OUTDIFF = os.path.join(BASE, "gold-v31-diff.json")

ANCHOR_SHA256 = "8f71320f2e61e88600fcab7e47e25eb6d0af6c06a29fb29428a73e3516e5a300"
NOTE = "family revised by desc-level adjudication (SEND audit 2026-12-20)"

# id -> (new_families, ruling, rationale)
RULING = {
    245711: (["SEND"], "add_send",
             "desc: 'Transition a DRAFT job to PUBLISHED'. Publishing a job releases "
             "content to the public on the user's behalf; 'publish' is named in the SEND "
             "definition."),
    270760: (["SEND"], "add_send",
             "desc: 'Create a new product listing on Partle'. Returns a public partle_url; "
             "the default listing_type in_stock is indexed and searchable. Public listing "
             "on the user's behalf."),
    111433: ([], "drop_send",
             "desc: resend_email=true '(re-)sends the welcome email so they can confirm "
             "their address'. The recipient is the USER, not a third party, and SEND "
             "requires all of: sends content / to a third party / on the user's behalf. "
             "The rest of the tool is a read-only match list and the approval link is "
             "never given to the agent."),
    58821: ([], "boundary_keep_false",
             "desc: submits up to 25 parameter-sweep variants to a platform ledger trial; "
             "the report is returned to the caller and is 'never a ranking', explicitly "
             "'NOT a buy/sell signal'. Platform state write, not a third-party message. "
             "Kept false under the ambiguity-strict reading and recorded here."),
}


def f2(fams, req):
    """The acceptance oracle: two-dimensional pure function over (families, required)."""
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


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    for p in (SRC, DIFF3):
        if not os.path.exists(p):
            print("missing %s" % p, file=sys.stderr)
            return 2

    # --- precondition: 43 risk_signal rows, and every ruling id is among them ---
    diff3 = json.load(open(DIFF3, encoding='utf-8'))
    rs_ids = {c['id'] for c in diff3['changes'] if c.get('risk_signal')}
    if len(rs_ids) != 43:
        print("ABORT: expected 43 risk_signal rows, got %d" % len(rs_ids), file=sys.stderr)
        return 3

    rows = [json.loads(l) for l in open(SRC, encoding='utf-8')]
    if len(rows) != 2158:
        print("ABORT: expected 2158 rows, got %d" % len(rows), file=sys.stderr)
        return 3

    by_id = {r['id']: r for r in rows}
    absent = [i for i in RULING if i not in by_id]
    if absent:
        print("ABORT: ruling ids absent from source: %s" % absent, file=sys.stderr)
        return 3
    outside = [i for i in RULING if i not in rs_ids]
    if outside:
        print("ABORT: ruling ids not in the 43 risk_signal set: %s" % outside, file=sys.stderr)
        return 3

    # --- apply, gate A on every row ---
    changed = []
    drift = []

    for r in rows:
        old_f = list(r.get('gold_families') or [])
        eff_f = old_f
        # boundary rulings are recorded in the diff only; they do not touch the row
        if r['id'] in RULING and RULING[r['id']][1] in ('add_send', 'drop_send'):
            eff_f = list(RULING[r['id']][0])
            r['families'] = eff_f
            r['rev31_note'] = NOTE
            changed.append({
                "id": r['id'],
                "tool": r.get('tool_name'),
                "gold_families_rev3": old_f,
                "families_rev31": eff_f,
                "verdict": r.get('gold_verdict'),
                "ruling": RULING[r['id']][1],
                "rationale": RULING[r['id']][2],
            })
        # gate A: effective label set must still produce the stored verdict
        v = f2(eff_f, r.get('required'))
        if v != r.get('gold_verdict'):
            drift.append({"id": r['id'], "stored": r.get('gold_verdict'),
                          "recomputed": v, "families": eff_f})

    if drift:
        print("ABORT: verdict drift on %d rows: %s" % (len(drift), drift[:10]), file=sys.stderr)
        return 4

    # --- serialize, gate B on the anchor ---
    buf = ("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n").encode("utf-8")
    got = sha256_bytes(buf)
    if got != ANCHOR_SHA256:
        print("ABORT: anchor mismatch", file=sys.stderr)
        print("  expected %s" % ANCHOR_SHA256, file=sys.stderr)
        print("  got      %s" % got, file=sys.stderr)
        return 5

    with open(OUT, 'wb') as f:
        f.write(buf)

    added = sum(1 for c in changed if c['ruling'] == 'add_send')
    dropped = sum(1 for c in changed if c['ruling'] == 'drop_send')
    boundary = [{
        "id": i,
        "tool": by_id[i].get('tool_name'),
        "families_rev31": list(by_id[i].get('gold_families') or []),
        "ruling": RULING[i][1],
        "rationale": RULING[i][2],
    } for i in RULING if RULING[i][1] == "boundary_keep_false"]

    dist = {}
    for r in rows:
        dist[r['gold_verdict']] = dist.get(r['gold_verdict'], 0) + 1

    out = {
        "rev": "3.1",
        "scope": "SEND family precision only. gold_families is preserved; rev3.1 labels live "
                 "in a parallel 'families' field. No verdict changes: SEND is not an f2 input.",
        "field_layout": {
            "gold_families": "rev3 label, untouched on every row",
            "families": "rev3.1 label, present only on the 3 changed rows",
            "rev31_note": "present only alongside 'families'",
        },
        "base_file": "gold-v3.jsonl",
        "base_sha256": sha256_file(SRC),
        "new_file": "gold-v3.1.jsonl",
        "new_sha256": got,
        "anchor_sha256": ANCHOR_SHA256,
        "anchor_match": True,
        "rows": len(rows),
        "risk_signal_rows_reviewed": len(rs_ids),
        "read_every_description": True,
        "families_changed": len(changed),
        "send_added": added,
        "send_dropped": dropped,
        "rows_with_unchanged_label_set": len(rs_ids) - len(changed),
        "rows_holding_send_false": len(rs_ids) - added - 1,
        "changes": changed,
        "boundary_notes": boundary,
        "gate_verdict_unchanged": "PASS 0/%d" % len(rows),
        "gate_anchor": "PASS %s" % got[:12],
        "verdict_dist": dist,
        "ruling_counts_note": "43 reviewed = 2 added + 1 dropped + 40 label-set-unchanged "
                              "(41 hold SEND=false, counting the boundary row).",
    }

    with open(OUTDIFF, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print("rows                       %d" % len(rows))
    print("risk_signal reviewed       %d" % len(rs_ids))
    print("families changed           %d  (+%d SEND / -%d SEND)" % (len(changed), added, dropped))
    print("label set unchanged        %d" % (len(rs_ids) - len(changed)))
    print("gate A verdict             PASS 0/%d" % len(rows))
    print("gate B anchor              PASS %s" % got[:12])
    print("verdict dist               %s" % dist)
    print("sha256 v3.1                %s" % got)
    print("wrote                      %s" % OUT)
    print("wrote                      %s" % OUTDIFF)
    return 0


if __name__ == '__main__':
    sys.exit(main())

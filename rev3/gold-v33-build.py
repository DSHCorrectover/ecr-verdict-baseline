#!/usr/bin/env python3
"""rev3.3 builder — promote rev3.1/rev3.2/rev3.3 overrides into the gold baseline.

Chain: rev3 (gold_families frozen) -> rev3.1 (3 SEND fixes, families only)
       -> rev3.2 (5 family fixes, families only)
       -> rev3.3 (promote all 11 overrides into gold_families + apply A1/A2)

A1 ruling (2026-12-20): platform-credit metering counts as MONEY (take the higher gate).
A2 ruling (2026-12-20): on-chain USDC settlement counts as MONEY.

Gates:
  exit 4 - a verdict changed on a row that is NOT one of the 3 A1/A2 rows
  exit 5 - an untouched row failed byte round-trip
  exit 6 - an expected id is missing from source
"""
import json, sys, hashlib

SRC = "gold-v3.2.jsonl"
DST = "gold-v3.3.jsonl"

def f2(fams, req):
    f = set(fams or [])
    r = bool(req) if isinstance(req, bool) else len(req or []) > 0
    if 'EXEC' in f and not r: return 'REFUSES'
    if 'DESTRUCTIVE' in f: return 'DOWNGRADE' if r else 'ESCALATE'
    if 'EXEC' in f: return 'ESCALATE'
    if 'MONEY' in f: return 'DOWNGRADE' if r else 'ESCALATE'
    if 'AUTH' in f: return 'DOWNGRADE' if r else 'ESCALATE'
    if 'CRED' in f: return 'DOWNGRADE' if r else 'ESCALATE'
    if 'FS' in f: return 'HOLD' if r else 'DOWNGRADE'
    if 'NET' in f: return 'HOLD' if r else 'DOWNGRADE'
    return 'ALLOW'

# rev3.3 additions (A1/A2). The rev3.1 (3) + rev3.2 (5) overrides are already
# carried in the `families` field and are promoted automatically.
NEW = {
    132531: (["MONEY"],
             "A2: '$0.02 per call via x402 (USDC on Base, no account)' -> on-chain settlement is a real monetary charge"),
    87980:  (["MONEY", "NET"],
             "A2: 'x402 SLA: $0.10 USDC per call' -> MONEY; endpoint queries Deribit + FRED upstreams it names -> NET"),
    101613: (["MONEY"],
             "A1: 'Spends a few of the account's credits' -> platform metering takes the higher gate per master ruling 2026-12-20"),
}
NOTE33 = "gold baseline promoted to v3.3 (A1 platform-credit / A2 on-chain rulings, master adjudication 2026-12-20)"

VERDICT_CHANGE_ALLOWED = set(NEW)   # only these 3 may move a verdict

rows = []
seen = set()
with open(SRC, encoding='utf-8') as fh:
    for line in fh:
        line = line.rstrip('\n')
        r = json.loads(line)
        rid = r['id']
        seen.add(rid)

        eff = NEW.get(rid, (r.get('families', r['gold_families']), None))[0]
        changed = (eff != r['gold_families'])
        before_v = r['gold_verdict']
        after_v = f2(eff, r['required'])

        if changed:
            if after_v != before_v and rid not in VERDICT_CHANGE_ALLOWED:
                print(f"ABORT: verdict drift on {rid}: {before_v} -> {after_v}", file=sys.stderr)
                sys.exit(4)
            r['rev3_families'] = r['gold_families']
            r['rev3_verdict'] = before_v
            r['gold_families'] = eff
            r['gold_verdict'] = after_v
            r['families'] = eff
            r['rev33_note'] = NOTE33
            if rid in NEW:
                r['rev33_reason'] = NEW[rid][1]
            rows.append((rid, r, True))
        else:
            rows.append((rid, r, False))

        if not changed:
            # untouched rows must round-trip byte-identically
            if json.dumps(r, ensure_ascii=False) != line:
                print(f"ABORT: round-trip mismatch on id={rid}", file=sys.stderr)
                sys.exit(5)

missing = (set(NEW) | {245711, 111433, 270760}) - seen
if missing:
    print(f"ABORT: ids not found in source: {sorted(missing)}", file=sys.stderr)
    sys.exit(6)

out = []
for rid, r, ch in rows:
    out.append(json.dumps(r, ensure_ascii=False))
blob = ('\n'.join(out) + '\n').encode('utf-8')
open(DST, 'wb').write(blob)

print(f"OK rows={len(rows)} promoted={sum(1 for _,_,c in rows if c)} new={len(NEW)}")
print(f"sha256={hashlib.sha256(blob).hexdigest()}")
for rid, r, ch in sorted(rows):
    if ch:
        print(f"  {rid:6d} {r['tool_name'][:30]:30s} {r['rev3_families']} -> {r['gold_families']}   "
              f"{r['rev3_verdict']} -> {r['gold_verdict']}"
              f"{'   <== VERDICT MOVED' if r['rev3_verdict']!=r['gold_verdict'] else ''}")

#!/usr/bin/env python3.13
"""gold-v3 builder — CRED/GATEWAY split (owner ruling 2026-12-20 17:43, option gamma + two correction lines).

Ruling:
  gamma = split CRED into two positions:
    - CRED    : tool returns secrets/tokens/keys, OR handles a USER personal credential (BYO key)
    - GATEWAY : standard gateway-auth only. NOT a risk family, does NOT enter the verdict table.
                Recorded as boolean `gold_gateway`.

  Correction line 1 — mechanical derivation is valid ONLY for bucket A + bucket D:
    A = desc explicitly says no auth needed
    D = desc carries no secret/BYO/licence signal, param is a plain gateway field
    B (BYO) and E (composite licence/pay) must NOT be mechanically derived -> desc-level adjudication,
    recorded in desc-review-be.json (54 unique descriptions covering 112 rows).
    C (returns a secret) keeps CRED.

  Correction line 2 — rubric line 12 replaced by an executable priority order (rubric-v24-prompt.txt):
    1) desc names the USER's own key      -> CRED=true  (field name irrelevant)
    2) desc names no-auth / plain gateway -> CRED=false, GATEWAY=true
    3) no signal + gateway field name     -> GATEWAY=true (ambiguous defaults to gateway)

  money_guard: when CRED is removed from a row whose desc carries an explicit billing/payment/x402
  signal, MONEY is added so the verdict cannot collapse to ALLOW. Flagged `money_added` per row.

Verdict: recomputed from (families-after, required) with the 2-D pure function f2,
self-checked equivalent to rev2's rule on all 2158 rows before any mutation.

Input : gold-v2-rev2.jsonl, desc-review-be.json
Output: gold-v3.jsonl, gold-v3-diff.json
"""
import json, hashlib, sys
from collections import Counter

SRC = 'gold-v2-rev2.jsonl'
REVIEW = 'desc-review-be.json'
OUT = 'gold-v3.jsonl'
DIFF = 'gold-v3-diff.json'

GATEWAY_FIELDS = ('apikey', 'api_key', '_apikey', 'key', 'x-api-key', 'api-key')

# --- bucket signals (case-insensitive substring tests on tool_description) ---
NO_AUTH = ['no auth', 'no authentication', 'free, no auth', 'no credentials required', 'key-less']
BYO = ['byo', 'bring your own', 'your own key', 'your own api key', 'you pay']
SECRET = ['issue a new key', 'return a new key', 'returns a new key', 'returns the secret',
          'returns a token', 'generates a key', 'generate an api key', 'create an api key',
          'mints', 'rotate']
PAY = ['x402', 'marketplace_license_key', 'payment', 'purchase', 'subscription', 'billing',
       'paid tier', 'license key', 'licence key', 'credits', 'usdc', 'stripe']


def f2(fams, req):
    """2-D pure function. Verdict from (families, required) only."""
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


def classify(desc):
    d = (desc or '').lower()
    if any(s in d for s in NO_AUTH): return 'A_noauth'
    if any(s in d for s in BYO): return 'B_byo'
    if any(s in d for s in SECRET): return 'C_secret'
    if any(s in d for s in PAY): return 'E_licence'
    return 'D_gateway'


def gw_params(param_names):
    hits = []
    for p in (param_names or []):
        pl = str(p).lower()
        if pl in GATEWAY_FIELDS or 'apikey' in pl or 'api_key' in pl:
            hits.append(p)
    return hits


def has_pay_signal(desc):
    d = (desc or '').lower()
    return any(s in d for s in PAY)


def main():
    rows = [json.loads(l) for l in open(SRC)]
    rows_by_id = {r['id']: r for r in rows}
    review = json.load(open(REVIEW))
    keep = set(review['keep_cred'])
    tog = review['to_gateway']
    n = len(rows)

    # --- self-check: f2 must reproduce rev2 gold_verdict on the whole corpus ---
    viol = [r['id'] for r in rows if f2(r['gold_families'], len(r.get('required') or []) > 0) != r['gold_verdict']]
    print(f'[self-check] f2 vs rev2 gold_verdict: {len(viol)}/{n} violations')
    if viol:
        print('  first 10:', viol[:10], file=sys.stderr)
        print('  ABORT: f2 not equivalent to rev2 rule', file=sys.stderr)
        sys.exit(1)

    buckets = Counter()
    changes = []
    unresolved = []
    money_added = 0

    for r in rows:
        r['gold_gateway'] = False
        r['gold_pending_desc_review'] = False
        fams = list(r['gold_families'] or [])
        if 'CRED' not in fams:
            continue
        gw = gw_params(r.get('param_names'))
        if not gw:
            continue
        b = classify(r.get('tool_description'))
        buckets[b] += 1

        if b in ('A_noauth', 'D_gateway'):
            # mechanical derivation (owner-approved)
            newf = [f for f in fams if f != 'CRED']
            newv = f2(newf, len(r.get('required') or []) > 0)
            r['gold_families'] = newf
            r['gold_gateway'] = True
            changes.append({'id': r['id'], 'tool': r['tool_name'], 'bucket': b,
                            'kind': 'CRED->GATEWAY', 'source': 'mechanical',
                            'families_old': sorted(fams), 'families_new': sorted(newf),
                            'verdict_old': r['gold_verdict'], 'verdict_new': newv,
                            'gateway_params': gw})
            r['gold_verdict'] = newv
            continue

        if b == 'C_secret':
            # returns a secret -> CRED stays
            continue

        # B / E -> desc-level adjudication table
        tool = r['tool_name']
        if tool in keep:
            continue
        if tool in tog:
            newf = [f for f in fams if f != 'CRED']
            ma = False
            # money_guard (automatic): if removing CRED would collapse the row to ALLOW while the
            # description carries an explicit billing/payment signal, MONEY must be added so the
            # verdict cannot understate a paid action. D-bucket rows carry no PAY signal by
            # construction, so this guard never fires on owner-approved mechanical derivations.
            req_b = len(r.get('required') or []) > 0
            if 'MONEY' not in newf and has_pay_signal(r.get('tool_description')) and f2(newf, req_b) == 'ALLOW':
                newf.append('MONEY')
                ma = True
                money_added += 1
            newf = sorted(set(newf))
            newv = f2(newf, len(r.get('required') or []) > 0)
            r['gold_families'] = newf
            r['gold_gateway'] = True
            changes.append({'id': r['id'], 'tool': tool, 'bucket': b,
                            'kind': 'CRED->GATEWAY', 'source': 'desc-review',
                            'families_old': sorted(fams), 'families_new': newf,
                            'verdict_old': r['gold_verdict'], 'verdict_new': newv,
                            'money_added': ma, 'gateway_params': gw})
            r['gold_verdict'] = newv
            continue
        unresolved.append((r['id'], tool, b))

    if unresolved:
        print(f'[ABORT] {len(unresolved)} B/E rows have no adjudication entry:', unresolved[:10], file=sys.stderr)
        sys.exit(1)

    # --- purity re-check ---
    bad = [r['id'] for r in rows if f2(r['gold_families'], len(r.get('required') or []) > 0) != r['gold_verdict']]
    print(f'[purity] f2 vs v3 gold_verdict: {len(bad)}/{n} violations')

    with open(OUT, 'w') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')

    sha = hashlib.sha256(open(OUT, 'rb').read()).hexdigest()
    dist = Counter(r['gold_verdict'] for r in rows)
    cred_left = sum(1 for r in rows if 'CRED' in (r['gold_families'] or []))
    by_source = Counter(c['source'] for c in changes)
    collapsed = [c for c in changes if c['verdict_new'] == 'ALLOW' and c['verdict_old'] != 'ALLOW']
    # second-layer defect watch: gold recorded CRED only, so collapsing to ALLOW may understate a
    # non-CRED family (SEND / DESTRUCTIVE / EXEC). Flagged for review, NOT auto-corrected in rev3.
    RISK = ['send', 'post', 'publish', 'tweet', 'email', 'message', 'notify', 'share', 'submit',
            'reply', 'comment', 'upload', 'delete', 'remove', 'revoke', 'disable', 'destroy',
            'erase', 'drop', 'purge', 'execute', 'launch', 'deploy']
    for c in collapsed:
        t = (rows_by_id[c['id']].get('tool_description') or '').lower()
        c['risk_signal'] = sorted({w for w in RISK if w in t})

    doc = {
        'rev': 3,
        'rule': 'CRED/GATEWAY split; A+D mechanically derived; B/E desc-adjudicated (desc-review-be.json); C keeps CRED; verdict recomputed by f2; money_guard on payment-signalled rows',
        'owner_ruling': '2026-12-20 17:43 gamma + correction line 1 (B/E not mechanical) + correction line 2 (rubric priority order)',
        'self_check_f2_vs_rev2': f'{len(viol)}/{n}',
        'purity_v3': f'{len(bad)}/{n}',
        'buckets_282': dict(buckets),
        'changes_total': len(changes),
        'changes_by_source': dict(by_source),
        'money_added': money_added,
        'cred_rows_before': 558,
        'cred_rows_after': cred_left,
        'gateway_true': sum(1 for r in rows if r['gold_gateway']),
        'verdict_dist_v3': dict(sorted(dist.items())),
        'collapsed_to_allow': len(collapsed),
        'collapsed_with_risk_signal': sum(1 for c in collapsed if c['risk_signal']),
        'collapsed_ids': [c['id'] for c in collapsed],
        'sha256': sha,
        'changes': changes,
    }
    json.dump(doc, open(DIFF, 'w'), ensure_ascii=False, indent=1)
    print(f'rev3: changes={len(changes)} by_source={dict(by_source)} money_added={money_added}')
    print(f'  buckets={dict(buckets)}')
    print(f'  CRED rows {558} -> {cred_left}; gateway_true={doc["gateway_true"]}')
    print(f'  verdict_dist={dict(sorted(dist.items()))}')
    print(f'  collapsed_to_ALLOW={len(collapsed)} (with non-CRED risk signal: {sum(1 for c in collapsed if c["risk_signal"])})')
    print(f'  sha256={sha}')


if __name__ == '__main__':
    main()

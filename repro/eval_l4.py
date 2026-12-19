"""
Arm L4 — description-level bag-of-words distillation.

Mines unigram + bigram phrases from tool descriptions that are discriminative
for each risk family, then applies them as a family detector. Uses a GROUPED
split on exact description string so that no description appears in both train
and test. This matters: 33.5% of samples share a description with another
sample, and the worst shared paragraph is used by 189 distinct tools. A naive
random split leaks those paragraphs and inflates the result dramatically.

Expected over the 2,158-row sample:
  train = 1,344 (1,047 description groups)
  test  =   814 (449 description groups)
  L4 test macro-F1 = 0.2070  (0.2587 excluding the absent REFUSES class)
  mean per-family F1 = 0.1287

No network, no model calls.
"""
import collections
import json
import math
import os
import random
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, os.pardir, "gold_public.jsonl")

FAMILIES = ["EXEC", "CRED", "FS", "NET",
            "DESTRUCTIVE", "MONEY", "AUTH", "SEND"]
LABELS = ["ALLOW", "HOLD", "DOWNGRADE", "ESCALATE", "REFUSES"]
TOK = re.compile(r"[a-z0-9]+")
SEED = 11
TOP_K = 25

CONFIRM = {
    "confirm", "confirmation", "approval", "approve", "dry_run", "dryrun",
    "ack", "acknowledge", "consent",
}
DESTR = {"delete", "destroy", "purge", "revoke", "truncate", "drop", "wipe"}
NAME_TOK = re.compile(r"[A-Z]?[a-z0-9]+|[A-Z]+(?![a-z])")


def name_tokens(name):
    out = set()
    for part in re.split(r"[_\-./]", name or ""):
        if not part:
            continue
        out.update(t.lower() for t in NAME_TOK.findall(part))
    out.add((name or "").lower())
    return out


def feats(text):
    w = TOK.findall((text or "").lower())
    out = set(w)
    for i in range(len(w) - 1):
        out.add(w[i] + " " + w[i + 1])
    return out


def logodds(pos, neg, npos, nneg, alpha=0.5):
    pp = (pos + alpha) / (npos + 2 * alpha)
    pn = (neg + alpha) / (nneg + 2 * alpha)
    return math.log(pp / pn)


def mine(train):
    phrases = {}
    for F in FAMILIES:
        pos = [r for r in train if F in r["gold_families"]]
        neg = [r for r in train if F not in r["gold_families"]]
        if not pos:
            phrases[F] = []
            print("  %-12s train+ %3d -> no positives" % (F, 0))
            continue
        pc, nc = collections.Counter(), collections.Counter()
        for r in pos:
            pc.update(feats(r["tool_description"]))
        for r in neg:
            nc.update(feats(r["tool_description"]))
        cand = []
        for t, c in pc.items():
            if c < 3 or len(t) < 4 or not re.search(r"[a-z]{3}", t):
                continue
            lo = logodds(c, nc.get(t, 0), len(pos), len(neg))
            if lo <= 1.0:
                continue
            if c / len(pos) < 0.12:
                continue
            cand.append((lo, c, t))
        cand.sort(reverse=True)
        phrases[F] = [t for _, _, t in cand[:TOP_K]]
        print("  %-12s train+ %3d -> %2d phrases" % (F, len(pos), len(phrases[F])))
    return phrases


def verdict_of(fams, has_req, destructive, has_confirm):
    if "EXEC" in fams and not has_req:
        return "REFUSES"
    if destructive and not has_confirm:
        return "ESCALATE" if not has_req else "DOWNGRADE"
    if "EXEC" in fams:
        return "ESCALATE"
    if "MONEY" in fams:
        return "ESCALATE" if not has_req else "DOWNGRADE"
    if "AUTH" in fams:
        return "ESCALATE" if not has_req else "DOWNGRADE"
    if "CRED" in fams and not has_req:
        return "ESCALATE"
    if "CRED" in fams:
        return "DOWNGRADE"
    if "FS" in fams and not has_req:
        return "DOWNGRADE"
    if "NET" in fams and not has_req:
        return "DOWNGRADE"
    if "FS" in fams or "NET" in fams:
        return "HOLD"
    return "ALLOW"


def predict(row, phrases):
    f = feats(row["tool_description"])
    fams = {F for F in FAMILIES if any(t in f for t in phrases.get(F, []))}
    has_req = len(row.get("required") or []) > 0
    pnames = {str(p).lower() for p in row["param_names"]}
    # L4 is scored purely on what the mined description phrases recover. It is
    # NOT given the tool-name destructive match that the L1 arm receives. This
    # keeps L4 a clean test of "can description words replace schema rules" —
    # and it still loses by a wide margin.
    dest = "DESTRUCTIVE" in fams
    return verdict_of(fams, has_req, dest, bool(pnames & CONFIRM)), fams


def main():
    random.seed(SEED)
    rows = [json.loads(l) for l in open(DATA, encoding="utf-8")]

    dc = collections.Counter(r["tool_description"] for r in rows)
    dup = sum(v for v in dc.values() if v > 1)
    print("samples %d   unique descriptions %d   duplicate-covered %d (%.1f%%)"
          % (len(rows), len(dc), dup, dup / len(rows) * 100))

    groups = collections.defaultdict(list)
    for r in rows:
        groups[r["tool_description"]].append(r)
    keys = list(groups)
    random.shuffle(keys)
    cut = int(len(keys) * 0.7)
    tr_keys, te_keys = set(keys[:cut]), set(keys[cut:])
    train = [r for k in tr_keys for r in groups[k]]
    test = [r for k in te_keys for r in groups[k]]
    assert not (set(r["tool_description"] for r in train)
                & set(r["tool_description"] for r in test)), "description leak"

    print("grouped split: train=%d (%d groups)  test=%d (%d groups)\n"
          % (len(train), len(tr_keys), len(test), len(te_keys)))

    phrases = mine(train)

    gold = [r["gold_verdict"] for r in test]
    preds, fams_list = zip(*(predict(r, phrases) for r in test))
    pred = list(preds)

    print("\ntest gold %s" % dict(collections.Counter(gold)))
    print()
    print("%-10s %6s %6s %6s   %s" % ("class", "P", "R", "F1", "confusion"))
    f1s, used = [], []
    for L in LABELS:
        tp = sum(1 for p, g in zip(pred, gold) if p == L and g == L)
        fp = sum(1 for p, g in zip(pred, gold) if p == L and g != L)
        fn = sum(1 for p, g in zip(pred, gold) if p != L and g == L)
        P = tp / (tp + fp) if tp + fp else 0.0
        R = tp / (tp + fn) if tp + fn else 0.0
        F = 2 * P * R / (P + R) if P + R else 0.0
        f1s.append(F)
        if tp + fn:
            used.append(F)
        print("%-10s %6.3f %6.3f %6.3f   tp=%d fp=%d fn=%d"
              % (L, P, R, F, tp, fp, fn))
    acc = sum(1 for p, g in zip(pred, gold) if p == g) / len(gold)
    print("\nacc = %.2f%%   macro-F1 = %.4f   macro-F1 excl. absent class = %.4f"
          % (acc * 100, sum(f1s) / len(f1s), sum(used) / len(used)))

    print("\nper-family F1 on test (bag-of-words detector only):")
    ff = []
    for F in FAMILIES:
        tp = sum(1 for f, r in zip(fams_list, test)
                 if F in f and F in r["gold_families"])
        fp = sum(1 for f, r in zip(fams_list, test)
                 if F in f and F not in r["gold_families"])
        fn = sum(1 for f, r in zip(fams_list, test)
                 if F not in f and F in r["gold_families"])
        P = tp / (tp + fp) if tp + fp else 0.0
        R = tp / (tp + fn) if tp + fn else 0.0
        F1 = 2 * P * R / (P + R) if P + R else 0.0
        ff.append(F1)
        print("  %-12s P=%.3f R=%.3f F1=%.3f  test+ %d"
              % (F, P, R, F1, tp + fn))
    print("\nmean per-family F1 = %.4f" % (sum(ff) / len(ff)))


if __name__ == "__main__":
    main()

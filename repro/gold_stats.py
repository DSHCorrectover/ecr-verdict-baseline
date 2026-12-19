"""
Sample statistics — class balance, family coverage, and the boilerplate
duplication rate that makes a naive random train/test split invalid.

Run this first if you are checking the ablation's premise.
"""
import collections
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, os.pardir, "gold_public.jsonl")

FAMILIES = ["EXEC", "CRED", "FS", "NET",
            "DESTRUCTIVE", "MONEY", "AUTH", "SEND"]


def main():
    rows = [json.loads(l) for l in open(DATA, encoding="utf-8")]
    n = len(rows)
    print("samples: %d\n" % n)

    print("verdict distribution:")
    for k, v in collections.Counter(r["gold_verdict"] for r in rows).most_common():
        print("  %-10s %5d  %5.2f%%" % (k, v, v / n * 100))

    print("\nfamily positives:")
    for F in FAMILIES:
        c = sum(1 for r in rows if F in r["gold_families"])
        print("  %-12s %5d  %5.2f%%" % (F, c, c / n * 100))

    print("\ndescription boilerplate:")
    dc = collections.Counter(r["tool_description"] for r in rows)
    dup = sum(v for v in dc.values() if v > 1)
    print("  unique descriptions:   %d / %d" % (len(dc), n))
    print("  duplicate-covered:     %d (%.1f%%)" % (dup, dup / n * 100))
    print("  most-shared paragraphs (tool count):")
    for desc, c in dc.most_common(5):
        if c < 2:
            break
        print("    %4d  %s" % (c, (desc[:70] + "...") if len(desc) > 70 else desc))

    print("\nstratum sizes:")
    for k, v in collections.Counter(r["stratum"] for r in rows).most_common():
        print("  %-16s %5d" % (k or "(unset)", v))

    print("\nrequired-parameter presence:")
    has = sum(1 for r in rows if r["required"])
    print("  has required params:   %d (%.1f%%)" % (has, has / n * 100))
    print("  no required params:    %d (%.1f%%)" % (n - has, (n - has) / n * 100))


if __name__ == "__main__":
    main()

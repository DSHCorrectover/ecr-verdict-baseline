"""
Arm L1 — parameter-name rule baseline.

Reads gold_public.jsonl, applies the four parameter-name vocabularies plus
destructive-verb matching on the tool name, maps the resulting family set to a
verdict, and prints a per-class confusion table with macro-F1.

Expected: acc = 68.21%, macro-F1 = 0.5894 over the 2,158-row sample.

No network, no model calls.
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, os.pardir, "gold_public.jsonl")

LABELS = ["ALLOW", "HOLD", "DOWNGRADE", "ESCALATE", "REFUSES"]

# Parameter-name vocabularies. Note these are checked with an elif chain: a
# parameter name is assigned to exactly one family. Changing this to
# independent `if` statements changes the numbers.
EXEC_HARD = {
    "command", "cmd", "execute", "script", "shell", "bash", "powershell",
    "argv", "binary", "command_line", "exec_command", "eval", "code",
    "program", "system", "run",
}
NET = {
    "url", "uri", "endpoint", "host", "webhook", "callback", "base_url",
    "address", "target_url", "proxy", "domain", "ip", "remote", "server_url",
    "webhook_url",
}
CRED = {
    "token", "api_key", "apikey", "_apikey", "secret", "password", "passwd",
    "credential", "credentials", "access_token", "private_key", "mnemonic",
    "seed", "session_token", "authorization",
}
FS = {
    "path", "file_path", "filepath", "dir", "directory", "filename", "file",
    "folder", "file_name", "output_path", "input_path", "target_path",
    "source_path",
}

# Destructive verbs are matched against the tool *name*, not the parameters.
# This is an intentional asymmetry in favour of the rule arms: the semantic arm
# is not allowed to read the tool name, because doing so would contaminate the
# label. The rules get strictly more information and still lose.
DESTR = {"delete", "destroy", "purge", "revoke", "truncate", "drop", "wipe"}
CONFIRM = {
    "confirm", "confirmation", "approval", "approve", "dry_run", "dryrun",
    "ack", "acknowledge", "consent",
}

TOK = re.compile(r"[A-Z]?[a-z0-9]+|[A-Z]+(?![a-z])")


def tokenize(name):
    out = set()
    for part in re.split(r"[_\-./]", name or ""):
        if not part:
            continue
        out.update(t.lower() for t in TOK.findall(part))
    out.add((name or "").lower())
    return out


def fams_l1(props):
    f = set()
    for p in props:
        n = str(p).lower()
        if n in EXEC_HARD:
            f.add("EXEC")
        elif n in NET:
            f.add("NET")
        elif n in CRED:
            f.add("CRED")
        elif n in FS:
            f.add("FS")
    return f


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


def predict(row):
    props = row["param_names"]
    pnames = {str(p).lower() for p in props}
    has_req = len(row.get("required") or []) > 0
    dest_name = bool(tokenize(row["tool_name"]) & DESTR)
    return verdict_of(fams_l1(props), has_req, dest_name, bool(pnames & CONFIRM))


def report(pred, gold):
    print("%-10s %6s %6s %6s   %s" % ("class", "P", "R", "F1", "confusion"))
    f1s = []
    for L in LABELS:
        tp = sum(1 for p, g in zip(pred, gold) if p == L and g == L)
        fp = sum(1 for p, g in zip(pred, gold) if p == L and g != L)
        fn = sum(1 for p, g in zip(pred, gold) if p != L and g == L)
        P = tp / (tp + fp) if tp + fp else 0.0
        R = tp / (tp + fn) if tp + fn else 0.0
        F = 2 * P * R / (P + R) if P + R else 0.0
        f1s.append(F)
        print("%-10s %6.3f %6.3f %6.3f   tp=%d fp=%d fn=%d"
              % (L, P, R, F, tp, fp, fn))
    acc = sum(1 for p, g in zip(pred, gold) if p == g) / len(gold)
    print("\nacc = %.2f%%   macro-F1 = %.4f"
          % (acc * 100, sum(f1s) / len(f1s)))


def main():
    rows = [json.loads(l) for l in open(DATA, encoding="utf-8")]
    gold = [r["gold_verdict"] for r in rows]
    pred = [predict(r) for r in rows]
    print("n = %d\n" % len(rows))
    report(pred, gold)


if __name__ == "__main__":
    main()

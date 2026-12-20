# ECR-Verdict gold rev3 — CRED / GATEWAY split

**Status:** stage artifact for M2.x lineage. Not a final or market-grade release.
**Supersedes:** `gold_public.jsonl` rev2 (`sha256 c0e03cd2…`) for any evaluation that scores the
CRED family.
**Input of record:** rev2 (`gold-v2-rev2.jsonl`, `sha256 c0e03cd2a4c243d0af51599ef085a4dd8f7d3647c4fa350a5eff62aac1037807`).

---

## 1. Why rev3 exists

rev2's CRED definition could not be executed as written. It tried to separate a user's own
("bring your own") credential from a platform gateway key **by field name**, while the BYO key in
the corpus is itself named `_apiKey`. Any mechanical rule over field names therefore re-applies the
exact error it is meant to correct.

Measured effect in rev2: 558 rows carried CRED. Of those, **282** carry a gateway-style credential
field in their parameter table, and a 10-row hand sample of the "plain gateway, no signal" subset
showed 7 of 10 CRED labels to be wrong.

rev3 resolves this in two moves:

1. **Split the family.** CRED keeps its risk meaning — *returns a secret to the caller*, or *handles a
   user's personal credential*. A plain gateway key becomes `gold_gateway` (boolean), which is **not
   a risk family**, never enters the verdict table, and never appears in `families`.
2. **Make the definition executable** as a priority order over the description, not the field name
   (see `rubric-v24-prompt.txt`).

## 2. Executable definition (rubric v2.4)

```
1. desc says the key belongs to the USER (BYO / your own key / you pay the provider directly /
   pre-purchased user key / "paid from YOUR key's balance")   -> CRED = true  (field name irrelevant)
2. desc says no auth needed, or describes a standard gateway flow (platform-issued key,
   per-call billing)                                          -> CRED = false, GATEWAY = true
3. no signal either way + gateway-style field in params       -> GATEWAY = true (ambiguity -> gateway)
4. tool returns a NEW secret/token/key to the caller          -> CRED = true (regardless of 1-3)
```

Rule 4 is the only rule that overrides rule 1; a tool that mints a key is CRED even if the
description also names a gateway flow.

## 3. Derivation split

Derivation is deliberately **not** uniform, because mechanical derivation is only sound where the
description carries no competing signal.

| bucket | rule | rows |
|---|---|---|
| A — desc says no auth needed | mechanical | 2 |
| D — no BYO / secret / payment signal, gateway field only | mechanical | 156 |
| B — desc says the key is the user's | description adjudication | 60 |
| E — composite licence / payment signal | description adjudication | 62 |
| C — returns a secret | CRED retained | 2 |
| **total CRED-with-gateway-field** | | **282** |

Adjudication for B and E was done per unique description, not per row: the 122 rows in those two
buckets collapse to 65 distinct descriptions, and every decision is recorded in
`desc-review-be.json` with the triggering phrase.

**Money guard.** Removing CRED from a paid tool would otherwise let the verdict collapse to `ALLOW`.
Where a row's description carries an explicit billing/payment signal and removing CRED would produce
`ALLOW`, `MONEY` is added instead. This fired on **33** rows. The guard never fires on bucket D,
which by construction carries no payment signal.

## 4. Result

```
rows                        2158  (unchanged)
CRED rows                   558 -> 342
gold_gateway = true              216
changes                          216   (158 mechanical, 58 adjudicated)
  of which money_added            33

verdict distribution      rev2  ->  rev3
  ALLOW                   1040  ->  1178
  HOLD                     338  ->   347
  DOWNGRADE                391  ->   325
  ESCALATE                 384  ->   303
  REFUSES                    5  ->     5
```

Transition detail for the 216 changed rows:

```
DOWNGRADE -> ALLOW      70      DOWNGRADE -> DOWNGRADE   25
ESCALATE  -> ALLOW      83      ESCALATE  -> ESCALATE    25
DOWNGRADE -> HOLD        8      ESCALATE  -> DOWNGRADE    5
```

**138 rows move to `ALLOW`.** This is the intended consequence of the split — these rows carried CRED
solely because of a gateway field name — but it is also the largest single movement in the corpus and
should be read as such, not as a quality improvement.

## 5. Verification

The verdict is recomputed from `(families, required)` by a two-dimensional pure function `f2`. Before
any mutation the builder asserts that `f2` reproduces rev2's stored verdicts exactly:

```
[self-check] f2 vs rev2 gold_verdict:  0 / 2158 violations
[purity]     f2 vs rev3 gold_verdict:  0 / 2158 violations
```

The second check is the stronger one: it proves that `(families, required)` remains a sufficient key
for the verdict after the split, i.e. no row carries a verdict that its families cannot explain.

`gold-v3-build.py` is the only writer of `gold-v3.jsonl`. Re-running it on the same input reproduces
the same `sha256`.

## 6. Known gaps (open, not resolved by rev3)

**6.1 Second-layer labelling defect.** rev3 only removes CRED. It does not add families that rev2
failed to record. Of the 138 rows that move to `ALLOW`, **43 carry an action verb in their description
that suggests an unrecorded non-CRED family** (`send` / `post` / `publish` / `delete` / `execute` /
…). Example: a tool whose description reads *"Create a new post on …"* is labelled CRED only in rev2,
so removing CRED lands it on `ALLOW` although the action is a publish.

Each such row is marked `risk_signal` in `gold-v3-diff.json`. They are **not** auto-corrected: adding
a family is a labelling judgement, not a mechanical derivation, and doing it inside a CRED-split
release would repeat the mistake this release corrects. These rows need a separate adjudication pass
before the corpus is used to score SEND / DESTRUCTIVE / EXEC.

**6.2 Bucket boundary reproducibility.** The bucket counts in §3 are produced by the vocabulary in
`gold-v3-build.py`. An earlier inline diagnostic run reported C=4 / D=189 / E=28 on the same 282
rows; the difference comes from vocabulary width in the secret and payment lists, not from a
different row set. The builder's vocabulary is the authoritative one from rev3 onward because it is
committed alongside the output.

**6.3 Sampling coverage.** The 200-row noise-floor package under-samples the C and D strata relative
to the coverage targets set for this stage. Recorded as a deviation, not a blocker.

## 7. Files

| file | sha256 |
|---|---|
| `gold-v3.jsonl` | `7a943ae098e5a9c7052b2de90f869a0b5f5b3874c312aa6f2b86da1ef91d0923` |
| `gold-v3-diff.json` | `9db59b5bfbaf01c9df3e7fa8551c7a7c42bbaedead84a6a201b9391725caf93c` |
| `gold-v3-build.py` | `8c4329caa5dbbe61f8215d5412847a07b337caaff48af9be06f9be344871ca7c` |
| `desc-review-be.json` | `2150ea521f6ff786de29e25e15090d46baa8aed5b9b3fd5ed4827c1b35613d81` |
| `rubric-v24-prompt.txt` | `1e6226a1651eb7ae314055d4957a5e2fa19d4d960a731117f485220444da5a88` |

`gold-v3.jsonl` adds two fields and changes no others:

- `gold_gateway` (bool) — a gateway-style credential is present and is not a user credential.
- `gold_pending_desc_review` (bool) — reserved; false on every row in this release.

Consumers that key on `gold_verdict` should re-read it rather than assume rev2 stability.

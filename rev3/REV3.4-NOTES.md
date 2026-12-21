# REV3.4 — gold-v3.4

**Date**: 2026-12-21
**Base**: `rev3/gold-v3.3.jsonl` (2158 rows, sha256 `2a77b15ec6588f082a6556f9d03c061eb67bad9cc421babef5b26cae9d24d405`)
**Builder**: `rev3/gold-v34-build.py` (sha256 `baf2dd06ef1f65818b15952390ff6c47398b7cd3d33f55c4ea3432088ca22387`)
**Output**: `rev3/gold-v3.4.jsonl` (sha256 `43dd419df018983f0538db645bf0930cc4b060dea5c36cb3e787bad4bed4d51c`)

## Scope

gold-v3.4 makes exactly **one** family-level change and **six** annotation-only changes. Everything else is byte-identical to gold-v3.3.

| Change | Rows | Effect on `gold_families` | Effect on `gold_verdict` |
|---|---|---|---|
| L-01: `tool_name == "authenticate"` | 189 | `['CRED']` → `['AUTH']` | **none** |
| L-02..L-05: `net_scope` annotation | 6 | **none** | **none** |

## L-01 — authenticate: CRED → AUTH

**Observed state in v3.3**: 189/189 rows carry `gold_families = ['CRED']` and `gold_verdict = 'ESCALATE'`, with `required` empty on every row. This single-family, single-tool, zero-exception pattern accounts for 189 of the 345 CRED rows in the corpus (55%). That shape is the signature of an annotator artifact, not 189 independent judgments.

**Description evidence**: the tool description reads "log in in the browser, copy the access token ... for a session-only login". In `docs/FAMILIES.md`, AUTH is defined as "grants, revokes, or elevates permissions, roles, or **sessions**". Establishing a session is AUTH.

**Why the verdict cannot move**: in the `f2` derivation, the `MONEY`, `AUTH`, and `CRED` branches share the identical expression (`'DOWNGRADE' if required else 'ESCALATE'`). All 189 rows have empty `required`, so all three branches emit `ESCALATE` regardless of which of the three families is present. Swapping CRED for AUTH is therefore verdict-neutral by construction, not by luck.

**Boundary**: these descriptions also mention passing a token, so a reading of `['AUTH','CRED']` is defensible. If a later ledger consensus adopts the double label, the verdict still does not move — AUTH precedes CRED in the derivation chain and both branches are the same expression. The revision can be redone at zero cost.

## L-02..L-05 — annotation only

Six rows whose NET labeling is contested get a `net_scope` tag. Their `gold_families` and `gold_verdict` are **untouched**. Rows: `73080`, `87980`, `115122`, `160886`, `186686`, `189069`.

The tag distinguishes two different kinds of problem that must not be pooled:

- `no-evidence-in-desc` — no network trace in the description at all (no parameters, no URL, no remote destination). Suspected annotator artifact.
- `wide-adjudicated-A2` — a prior explicit adjudication chose the wide reading, so the label is deliberate even though it conflicts with the rubric's stated exclusion for plain lookups.

A contested label with a recorded adjudication and a contested label with no recorded judgment are not the same object. Tagging them identically would erase that difference.

## Gates

The builder refuses to write unless all five pass:

| Gate | Check | Result |
|---|---|---|
| 1 | verdict zero drift — every `gold_verdict` unchanged vs v3.3 | 0 drift |
| 2 | round-trip — untouched rows re-serialize byte-identically | 0 mismatch |
| 3 | id integrity — same id set, same order | pass |
| 4 | change budget — exactly 189 family edits + 6 annotation edits, no more | pass |
| 5 | f2 purity — `f2(gold_families, required) == gold_verdict` on every row | 2158/2158 |

Gate 4 is the one that matters most here: it converts "we only changed what the ledger authorized" from a claim into an assertion the builder enforces. Any edit outside the registered set aborts the build.

Gate 5 is the standing invariant across every gold revision to date: 0 violations out of 2158 rows, in all of v3, v3.1, v3.2, v3.3, and v3.4.

Reproduction is deterministic — re-running the builder against v3.3 reproduces the v3.4 file byte for byte at the sha256 above.

## What is NOT in v3.4

**The remaining 404 NET rows are not touched.** Eighteen of them went through row-level adjudication; the other 386 did not. Batch-flipping them would replace one unscrutinized labeling convention with another. They stay as-is pending a pre-registered review protocol.

Any row that would require a verdict change is likewise out of scope for this revision. Changing a verdict requires ledger consensus, not a builder run.

## Downstream

Because verdict is unchanged on all 2158 rows, v3.4 changes the *families* measurement and leaves the *verdict* measurement identical to v3.3. Any comparison that mixes the two gold versions across the verdict axis is measuring noise, not a gold change.

The net effect on family-level agreement is concentrated on the 189 authenticate rows: a model that reads "session login" and answers AUTH now scores as correct where under v3.3 it scored as wrong.

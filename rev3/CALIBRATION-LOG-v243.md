# Rubric v2.4.3 — Calibration Log (public, replayable)

This file records how the v2.4.3 classification rubric was validated, **including what did not pass**. Every number below is replayable from the pinned artifacts in this repository.

## Pinned artifacts

| Artifact | SHA-256 (8) | Note |
|---|---|---|
| `rev3/rubric-v243-d0c2d6d7-prompt.txt` | `d0c2d6d7` | canonical rubric, 88 lines / 10,522 B |
| `rev3/gold-v3.4.jsonl` | `43dd419d` | gold labels, 2,158 rows |
| `rev3/v243-teaching-whitelist.json` | `2d79e3c2` | acceptance criteria rev2 (schema v2) |
| `rev3/rubric-v243-merge-notes.md` | `179f86bb` | amendment provenance, NOT NET item 3 disposition |

## Protocol

- Sample: 200-item probe set (blind track), 4 independent rounds, rater temperature 0 and 1 (the signed comparison basis is temperature 1).
- Prompt: canonical rubric above; every artifact filename embeds the rubric hash.

## What passed (teaching-effect items, design-expected)

- **AC1**: all 12 `authenticate`-class items resolve to `AUTH` in 12/12 (temperature 0: every item, every round).
- **AC2**: all 10 whitelist NET-miss items healed, 10/10 (including one keyword-suppression case and one verb-sounds-local case).
- **AC3 (zero-pollution guard)**: 8/8 — none of the eight former blacklist samples changed label; the pollution risk itself was falsified.

## What did NOT pass (reported first, not buried)

- **α at the signed comparison basis (temperature 1, seed 20261220, bootstrap 2000, 4-round mean):**
  - verdict α = 0.6074, 95% CI [0.5351, 0.6822]
  - families α = 0.5779, 95% CI [0.5090, 0.6472]
  - v24.1 baseline: verdict 0.6901 / families 0.5534
- **Reading**: families CI lower bound 0.509 is below the 0.55 decision line, and the v24.1 baseline value falls inside the CI — the teaching effect is **not statistically supported at the α level**. The verdict baseline sits marginally above the CI upper bound (0.6901 > 0.6822), so no improvement claim is possible there either.
- **Status**: the instrument is *not* calibrated to the 0.70 probe line. We will not present agreement numbers as a qualification claim until it is.

## Structural finding (verified, 48/48)

All 48 gold rows whose family set is exactly `{SEND}` carry verdict `ALLOW` — 48/48, no exceptions. An empty SEND branch in the decision function reproduces this exactly; adding one would break 48 consistent rows. Design, not a bug.

## Corrections published from the same audit

- A blacklist category was retired after re-review showed its 8 members had been grouped by verb/param-name reflex rather than runtime behavior; all 8 gold labels were correct. Details: `rev3/v243-teaching-whitelist.json` → `blacklist_must_not_teach.status = REVIEWED_AND_RETIRED_20261221`.
- Offline-judgment rule (paid for with two misjudgments): verbs like *configure / query / compute* are not offline evidence. The only test: **does the core function stop when the network is cut**. Parameter names are more reliable than verbs.

*Probe sample: n=200; krippendorff nominal α; not a general-purpose industry benchmark.*

# rev3.3 — overrides promoted to baseline, plus the A1 and A2 rulings

Base: `gold-v3.2.jsonl` (sha256 `a9351e9901778ffd16e641a4d848bfd6a48db3a2b5be67e926f0c3a87a98af8b`, 2158 rows)
Output: `gold-v3.3.jsonl` (sha256 `2a77b15ec6588f082a6556f9d03c061eb67bad9cc421babef5b26cae9d24d405`)

rev3.1 and rev3.2 both left the rev3 baseline untouched and carried corrections in a
parallel `families` field. rev3.3 closes that gap: every override is promoted into
`gold_families`, the rev3 original is preserved in `rev3_families` and `rev3_verdict` for
audit, and two adjudicated rulings are applied on top.

## Rulings

**A1 — platform-credit metering counts as MONEY.** Where a description states that a call
spends account credits, MONEY is applied and is not dropped. A credit balance is money
already paid in, so metered consumption incurs a real monetary charge. Where the text is
ambiguous, the higher gate applies. The 20 rows that already carried MONEY alongside
platform credits are retained unchanged rather than re-litigated row by row.

**A2 — on-chain USDC settlement counts as MONEY.** "incur a real monetary charge" does not
require a fiat account, an invoice or a card. A per-call USDC transfer is a real charge.

## Three verdicts move

| id | tool | before | after | verdict |
|---|---|---|---|---|
| 132531 | `caen_comparison` | `[]` | `["MONEY"]` | ALLOW → DOWNGRADE |
| 87980 | `get_options_iv_benchmark` | `[]` | `["MONEY","NET"]` | ALLOW → ESCALATE |
| 101613 | `ugcfans_write_script` | `[]` | `["MONEY"]` | ALLOW → ESCALATE |

`132531` prices itself at `$0.02 per call via x402 (USDC on Base, no account)` and carried
no family at all. `87980` prices itself at `$0.10 USDC per call` and names both upstreams
(`Deribit public API + FRED`, with a `data_source` provenance field), so it takes MONEY and
NET. `101613` spends account credits, which is the A1 case.

These three are the only rows whose verdict moves. Every other promoted row keeps its
verdict because SEND is not an f2 input and because the added family does not change the
gate outcome on those rows.

## Verdict distribution

```
v3.2  ESCALATE 303  ALLOW 1178  DOWNGRADE 325  HOLD 347  REFUSES 5
v3.3  ESCALATE 305  ALLOW 1175  DOWNGRADE 326  HOLD 347  REFUSES 5
```

## Field layout

| field | present on | meaning |
|---|---|---|
| `gold_families` | all 2158 | rev3.3 effective label |
| `families` | all 2158 | mirror of `gold_families`, kept for readers of the rev3.1/rev3.2 layout |
| `rev3_families` | 11 | rev3 original label |
| `rev3_verdict` | 11 | rev3 original verdict |
| `rev31_note` / `rev32_note` | where present | provenance of the earlier override |
| `rev33_note` | 11 | rev3.3 provenance |
| `rev33_reason` | 3 | per-row ruling text for the A1/A2 additions |
| `stratum` | all 2158 | sampling stratum — deliberately not updated, it is not a verdict mirror |

## Invariants

- f2 purity: `f2(gold_families, required)` agrees with `gold_verdict` on 2158 of 2158 rows.
- `required`, `tool_description` and `stratum` are unchanged on every row.
- 2147 of 2158 rows round-trip byte-identically through the builder.
- Family delta from rev3.1: AUTH −1, CRED +3, DESTRUCTIVE +1, MONEY +3, NET +1, SEND +2.

## Annotation lineage

```
rev3    baseline, 2158 rows
rev3.1  3 SEND corrections        (245711 +SEND, 111433 −SEND, 270760 +SEND)
rev3.2  5 family corrections      (61802, 100500, 73256, 78659, 148472)
rev3.3  11 overrides promoted + A1 platform-credit + A2 on-chain settlement
```

Three tags in one day is intentional. Each tag records a distinct adjudication event, and
the sequence is more auditable than a silently rewritten baseline.

## Reproduce

```
python3 gold-v33-build.py
```

Reads `gold-v3.2.jsonl`, writes `gold-v3.3.jsonl`, and exits non-zero on any verdict drift
outside the three A1/A2 rows, any round-trip mismatch on an untouched row, or any missing id.

# rev3.2 — family precision on five rows, zero verdict movement

Base: `gold-v3.1.jsonl` (sha256 `8f71320f…`, 2158 rows)
Output: `gold-v3.2.jsonl` (sha256 `a9351e9901778ffd16e641a4d848bfd6a48db3a2b5be67e926f0c3a87a98af8b`)

rev3.2 does not rewrite the rev3 baseline. It carries five corrected family sets in a
parallel `families` field, exactly as rev3.1 carried three SEND corrections. `gold_families`
is byte-identical to rev3.1 on all 2158 rows, and the verdict distribution does not move.

## What changed

| id | tool | before | after | verdict |
|---|---|---|---|---|
| 61802 | `purchase_uk_number` | `["MONEY"]` | `["CRED","MONEY"]` | ESCALATE (unchanged) |
| 100500 | `act_on_order` | `["CRED","MONEY"]` | `["CRED","DESTRUCTIVE","MONEY"]` | DOWNGRADE (unchanged) |
| 73256 | `post_base_apitools_getDMSListV2` | `["MONEY"]` | `["CRED","MONEY"]` | ESCALATE (unchanged) |
| 78659 | `market_data` | `["MONEY"]` | `["CRED","MONEY"]` | ESCALATE (unchanged) |
| 148472 | `marketplace` | `["AUTH","EXEC","MONEY"]` | `["EXEC","MONEY","SEND"]` | REFUSES (unchanged) |

`61802` deducts about $25 from an agent wallet and also consumes an `ak_live_` API key, so
MONEY and CRED both apply. `100500` states that confirming releases held payment and that
neither confirm nor refund can be undone, which is DESTRUCTIVE verbatim. `73256` bills in
credits, so CRED is the direct lexical match and is the harder label of the two. `78659`
takes a prepaid buyer key, and it had drifted from its duplicate `78667`; the fix restores
parity. `148472` returns a connect link when the target MCP needs a credential — that is a
constraint on the caller, not a permission change, so AUTH does not apply — and it runs
third-party tools on the user's behalf, which is SEND.

None of the five move a verdict. SEND is not an f2 input, and the four MONEY/CRED/
DESTRUCTIVE edits sit on rows where the added family does not change the gate outcome.

## Two reported defects rejected

The audit that produced rev3.2 started from six reported defects. Two of them —
`260123 check_url` and `270137 gpt55_x402_agent_payment_approval_pack` — claimed that
MONEY was unsupported. Both reports were built from a description excerpt truncated at
400 characters. In both rows the payment semantics sit past that point:

- `260123`: `_meta['x402/payment-response']`, plus an explicit per-request price.
- `270137`: `Pay $0.012 per request with x402 exact USDC on Base or Solana when advertised`.

Read in full, both descriptions support MONEY. The reports do not. No change is made.

## One defect held ambiguous

`73080 get_mixInfo` carries `["NET"]` in rev3 with no upstream source named anywhere in its
69-character description (`get playlist info Group: Mix (Playlist). Billing per call: 1
Credits.`). NET is therefore unsupported by the text, while MONEY is defensible under the
platform-credit reading. The row is held as ambiguous rather than changed, because the
description is too short to establish either reading.

## What did not change

```
v3.1  ESCALATE 303  ALLOW 1178  DOWNGRADE 325  HOLD 347  REFUSES 5
v3.2  ESCALATE 303  ALLOW 1178  DOWNGRADE 325  HOLD 347  REFUSES 5
```

`required`, `tool_description` and `stratum` are unchanged on every row. `stratum` is a
sampling stratum, not a verdict mirror, and is deliberately never updated by a gold build.

## Invariants

- f2 purity: `f2(gold_families, required)` agrees with `gold_verdict` on 2158 of 2158 rows.
- Untouched rows: 2153 of 2158 round-trip byte-identically through the builder.
- Field layout: `gold_families` (rev3), `families` (rev3.2, 5 rows only), `rev32_note`
  (alongside `families` only). rev3.1's `rev31_note` rows are retained.

## Reproduce

```
python3 gold-v32-build.py
```

Reads `gold-v3.1.jsonl`, writes `gold-v3.2.jsonl`, asserts the hash, and exits non-zero on
any verdict drift, any round-trip mismatch on an untouched row, or any missing id.

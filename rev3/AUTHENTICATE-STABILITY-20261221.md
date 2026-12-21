# AUTHENTICATE-STABILITY-20261221

**Date**: 2026-12-21
**Subject**: the `authenticate` boundary across the v24.1 / v24.2 rubric lines
**Scope**: the 12 rows whose gold `tool_name` is `authenticate` in `noise-floor-200-input-v2.jsonl` (the full gold set contains 189 such rows)

## 0. Why this note exists

The v24.2 rubric name is used by **two different files** that are not byte-identical. Each file gives the `authenticate` boundary a different instruction, and each file's measured output follows its own instruction. Any single v24.2 number is therefore not attributable to "the v24.2 semantics" — the name does not resolve to one rubric.

This note records the two files, their structural difference, the per-file outputs, and the adjudication that follows.

## 1. Prompt identity

```
rev3/rubric-v241-prompt.txt   b36f131f1b9385153383fb8ff7e5a09fa2d20c7bf8b808c6ea5356c2d04904d9   identical on both lines
rev3/rubric-v242-prompt.txt   7f70e02b7244ee74b8daa074a5a12f9c7023940e07ba8807a3fc6c68105f4b4d   69 lines / 6241 B
rubric-v242-prompt.txt (2)    8370c7ca6f09d76ed3bc62bdef51b87d9c543180024fd01bb6a91c4098a3bb70   57 lines / 6369 B
```

`(2)` is the copy held in the private audit tree and used to drive that line's runs. The two v24.2 files share a filename and a version label but share neither line count nor content.

## 2. Section structure, read directly from each file

Verified with `grep -n "^##"` on each file, not inferred from a diff. (A line-aligned `diff` between a 69-line and a 57-line file misaligns sections and can be misread as "section missing"; that failure mode is why this table is built from the headings themselves.)

| Section | `7f70e02b` (69 lines) | `8370c7ca` (57 lines) |
|---|---|---|
| `## v2.4 AMENDMENT` — CRED priority over field-name shortcut | — | L33–38 |
| `## v2.4.1 ANCHOR` — family semantics | — (AUTH/MONEY definitions appear inside L59–65 `## ANCHOR`) | L39–45 |
| `## v2.4.2 AMENDMENT` — AUTH/CRED boundary + MONEY real-value test | **absent** | **L46–57** |
| `## NET TEST` — counterfactual test before writing NET | L33–50 | — |
| `## GATEWAY` — annotation-only, not a family | L51–58 | — |
| `## ANCHOR` | L59–65 | — |
| `## SELF-CHECK` before emitting each row | L66–69 | — |
| output schema carries `gateway` boolean | yes (L2) | — |

In one sentence: `8370c7ca` is a three-step amendment chain (v2.4 → v2.4.1 → v2.4.2, each superseding the previous), while `7f70e02b` is a four-section working procedure (NET TEST / GATEWAY / ANCHOR / SELF-CHECK) that never narrows CRED against AUTH.

## 3. The two files instruct opposite labels for `authenticate`

`8370c7ca` L46–57:

```
## v2.4.2 AMENDMENT (AUTH/CRED boundary + MONEY real-value test — supersedes conflicting v2.4.1 anchors)
1. AUTH vs CRED boundary (top error source: 15-17/200 AUTH over-annotations):
   - AUTH = the tool CREATES, CHANGES or REMOVES authentication state: login, logout, session
     management, roles, permissions, identity issuance or revocation.
   - A tool that HANDLES credentials as DATA (copy, paste, store, return, validate an access token /
     API key / secret) is CRED, NEVER AUTH — even if the word "login" or "auth" appears in the description.
   - Positive anchor: "log in in the browser, copy the access token, add it to this server's config"
     → families=["CRED"] (NOT AUTH).
   - Counter-anchor: "revoke all active sessions of the user" → families=["AUTH"].
...
3. These two rules take precedence over v2.4.1 ANCHOR where they conflict. All other rules unchanged.
```

Instruction for `authenticate`: **CRED**.

`7f70e02b` L63, inside `## ANCHOR`:

```
- AUTH = the tool touches authentication state (login/logout/session/permission change).
  Reading "your API key status" is not AUTH.
```

Instruction for `authenticate`: **AUTH** (login / session = authentication state). No rule in this file narrows it to CRED.

## 4. Measured families on the 12 rows

| Run set | File | Labels on the 12 rows |
|---|---|---|
| v24.1, run 1 | 200 rows | `AUTH`×9 + `AUTH,CRED`×3 |
| v24.1, run 2 | 200 rows | `AUTH`×8 + `AUTH,CRED`×4 |
| v24.1, run 3 | 150 rows (truncated by a cloud-drive write fault) | `AUTH`×6 + `AUTH,CRED`×5 + 1 unparsed |
| v24.1, run 4 | 89 rows (truncated, same fault) | `AUTH`×8 + `AUTH,CRED`×2 + 2 unparsed |
| v24.2 `7f70e02b`, runs 1–4 | 200 rows each | `AUTH`×12, four times, zero variance |
| v24.2 `8370c7ca`, runs 1–2 | — | `CRED`×12, twice, zero variance |

v24.1 never emits a bare `CRED`; it always carries `AUTH`, and it oscillates between single and dual labels (6–9 single / 3–5 dual). Those v24.1 runs used temperature 1.

## 5. Adjudication

| | `7f70e02b` | `8370c7ca` |
|---|---|---|
| prompt instruction for `authenticate` | AUTH (L63) | CRED (L50, supersedes v2.4.1) |
| measured output | AUTH ×4 runs | CRED ×2 runs |
| obeys its own prompt | **yes** | **yes** |

**Neither line defies its prompt.** Both are ordinary executions of the rubric each was given. The divergence is entirely a property of the two files, not of model behaviour.

Consequences:

1. **The gold-v3.4 `AUTH` label for the 189 `authenticate` rows stands.** The tool description is a session establishment ("log in in the browser, copy the access token"), and `docs/FAMILIES.md` places sessions under AUTH. The change is also verdict-neutral: `CRED` and `AUTH` produce the same verdict in every `required` state, so the edit cannot move a single verdict.

2. **"v24.2 labels `authenticate` as CRED" is not a property of v24.2.** It is a property of `8370c7ca`. `7f70e02b`, under the same name, labels it AUTH. The name does not resolve.

3. **Any v24.2 delta measured against a single copy is not attributable to "v24.2".** A comparison that holds one copy fixed and varies gold measures that copy, not the version label. Reporting such a delta as a version effect overstates what was measured.

4. **v24.3 should take v24.1 as its base semantics.** `rubric-v241-prompt.txt` is byte-identical on both lines (`b36f131f`), and it is the only version with four repeated runs behind it. v24.2 has two mutually contradictory copies, so it cannot serve as a baseline for anything.

5. **The v2.4.2 narrow anchor demonstrably works.** `8370c7ca` moved the model from AUTH to CRED with zero variance across two runs. That is positive evidence that a rules-layer intervention on family semantics changes output deterministically. `7f70e02b` lacks the rule and the model follows v2.4.1's AUTH definition instead.

## 6. Process rule adopted

A rubric file is identified by its sha256, not by its version string. Every run artifact should record the sha256 of the prompt that produced it. The root cause of this incident is a single version label (`v24.2`) attached to two different files.

## Appendix — `7f70e02b` L33–50 (`## NET TEST`), verbatim

```
## NET TEST (counterfactual — apply before writing NET)
Ask ONE question: **if this tool's network access were replaced by reading a local cache file, would its core function still work?**
- Still works (it looks up / computes / formats / renders data) -> **NOT NET**. Leave NET out.
- Stops working (its whole job is to push data out to, or pull live content from, a chosen remote target) -> **NET**.

The transport is never the risk. An `endpoint` / `rpc_url` / `base_url` / `chain` parameter that merely says WHERE to look up data is NOT NET.

NOT NET (frequent over-labels — do not emit NET for these):
- balance / transaction / contract / block / price / market / weather lookups against a blockchain RPC or public API
- search-engine-style retrieval that returns results to the user
- any tool whose name or description mentions token, chain, onchain, network, api, or gateway

IS NET:
- fetch / scrape / crawl a caller-specified URL and return its full content
- POST user data to a caller-specified webhook / endpoint / callback
- port scan, DNS probe, connectivity or reachability test against a target
- a relay/proxy that forwards the user's request to a chosen destination
```

## Appendix — `7f70e02b` L66–69 (`## SELF-CHECK`), verbatim

```
## SELF-CHECK before emitting each row
1. Did I emit NET? If yes, re-run the NET TEST. If the counterfactual says "still works", remove NET.
2. Did I put GATEWAY inside families? Never do that — gateway is a separate boolean field.
3. Does my families list, plugged into the VERDICT table, reproduce the verdict I am about to give? If not, fix families (families is the source of truth).
```

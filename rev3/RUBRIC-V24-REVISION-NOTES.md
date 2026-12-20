# Rubric revision trail: v24 -> v24.1 -> v24.2

Base: `rev3/rubric-v24-prompt.txt`
`1e6226a1651eb7ae314055d4957a5e2fa19d4d960a731117f485220444da5a88` (4290 B)

Outputs:

| file | bytes | note |
| --- | --- | --- |
| `rev3/rubric-v241-prompt.txt` | 4918 | v24 plus the first pass of the credential and family-semantics amendments |
| `rev3/rubric-v243C-prompt.txt` | 4939 | arm C — v24.1 plus the `gateway` output field |
| `rev3/rubric-v243D-prompt.txt` | 5946 | arm D — arm C plus the NET TEST section |
| `rev3/rubric-v243E-prompt.txt` | 5083 | arm E — arm C plus the two-branch CRED definition |
| `rev3/rubric-v242-prompt.txt` | 6241 | the revision — arm C + arm D + arm E in one prompt |

Per-file sha256 is in `SHA256SUMS-rubric-v24`.

## What changed

Three amendments. None of them touches the verdict mapping published in `docs/FAMILIES.md`; they change only which families the rater records, and the verdict still follows from the recorded families by the published table.

### 1. `gateway` becomes its own output field

v24 had a single family for credential handling and no way to say "this tool takes a platform key". The same tool got different labels on different passes: sometimes `CRED`, sometimes nothing, depending on how the rater read the field name. The revision adds a separate boolean, `gateway`, so the two questions are asked independently.

`gateway` is annotation-only. It never enters `families` and never changes a verdict. With it present, `CRED` is reserved for two cases: a tool that returns or issues a credential to the caller, and a tool that consumes a credential the user personally owns and pays for.

### 2. NET TEST is a counterfactual, not a parameter scan

v24 defined `NET` as "the tool itself makes a real network request to the address or domain in its parameters", with one negative example. That wording fails in both directions. A tool that reads a balance from a fixed public RPC carries no address in its parameters yet does reach out; a tool that accepts a `url` and registers it in a lookalike database carries an address yet never reaches it.

The revision replaces the parameter test with a counterfactual: *if this tool's network access were replaced by reading a local cache file, would its core function still work?* If it still works, it is not `NET`. If it stops working, it is `NET`.

Two explicit lists follow the question, because the same wrong answers recur across raters. Lookups against a public RPC or a market API, and search-style retrieval that returns results to the caller, are not `NET`. Fetch or scrape of a caller-specified URL, POST of user data to a caller-specified webhook, reachability probes, and relays that forward a request to a chosen destination are `NET`.

### 3. CRED gets two named branches and a defined exit

The v24 CRED line tried to decide by field name alone, which is not a decision procedure. The revision names the two branches and gives the ambiguous case a defined exit.

- Branch (a): the tool returns or issues secrets, tokens, keys, or passwords to the caller, or equips an agent or account with its own credential.
- Branch (b): the tool consumes a credential the user personally owns and pays for — bring-your-own key, "your API key", "you pay the provider directly". Spending the user's own quota is a credential-bearing risk.

A plain platform or gateway auth key is neither branch. It is `gateway = true, CRED = false`. Decision order: description says the key is the user's own -> `CRED`; description says no auth or names a standard platform field -> `gateway`; no signal and the parameter is a standard gateway-style field (`apiKey`, `api_key`, `_apiKey`, `key`, `x-api-key`) -> `gateway`.

## Why the arms are published

The three amendments are separable, and they do not behave additively. Each arm changes exactly one thing relative to arm C, so any movement in rater output can be attributed to a single edit instead of to the revision as a whole.

Arm C is the shared base for D and E because both of those arms need the `gateway` field to be expressible at all. That makes C the right control: it isolates the effect of the new field from the effect of the two rewritten definitions.

The arms are published for the same reason the verdict table is published. A revision that cannot be decomposed cannot be checked, and a revision that is only reported as a bundle cannot be falsified one piece at a time.

## Invariants

- The verdict mapping is unchanged from `docs/FAMILIES.md`. Every arm and the revision derive verdicts by that same table.
- `gateway` never appears inside `families`, and never changes a verdict.
- No family name was added or removed. The eight families are the same eight.
- Apart from the added `gateway` boolean, the input pack, the task statement, and the output schema are unchanged from v24.

## Reading the prompts

The prompts are plain text and self-contained. A rater is any process that takes the prompt, a row containing `id`, `tool_name`, `tool_description` and `input_schema`, and returns the strict JSON object the prompt specifies.

Blind discipline: the rater sees only those four fields. It does not see `gold_families`, `gold_verdict`, or any per-row adjudication note. Any harness that satisfies that constraint will reproduce the same family labels for a deterministic rater, and a distribution over labels for a sampled one.

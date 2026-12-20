# We tested whether keyword rules can replace semantic judgment on MCP tool schemas. They can't.

**A four-arm ablation on 2,158 real MCP tool schemas.** Parameter-name matching reaches macro-F1 **0.5894**. Description-level bag-of-words distillation — trained, grouped-split, no leakage — reaches **0.2587**, *worse* than the rules it was supposed to replace. Only semantic judgment over the action–object–confirmation triple works.

This repository is the reproducible evidence for that claim. It ships the labelled sample, the two rule-based arms, and the numbers. It does **not** ship the semantic classifier — see [What is not here](#what-is-not-here).

Part of **Correctover ECR-Verdict**, stage M2.2.

> **Label revision (rev3).** The `CRED` family in `gold_public.jsonl` was split after publication: a
> plain gateway key is no longer a credential-exposure risk. `rev3/` carries the revised labels
> (`gold-v3.jsonl`, 216 verdict changes), the executable definition that replaces the field-name
> tie-break, and the per-description adjudication record. Read
> [`rev3/REV3-NOTES.md`](rev3/REV3-NOTES.md) before scoring anything against the CRED family. The
> ablation numbers above are unaffected — they are computed on the rev2 labels and remain the record
> of that run.

> **Label revision (rev3.1).** Splitting `CRED` collapsed 138 rows to `ALLOW` and exposed a second
> defect: 43 of those rows carried a mechanical `SEND` hint — a bare action verb — that had never
> been adjudicated against the definition. All 43 descriptions were read in full. Three labels
> changed (+2 `SEND`, −1 `SEND`), one boundary row is recorded with a note, 40 hold. **No verdict
> moved**, because `SEND` is not an input to the verdict function — and the builder proves this
> rather than asserting it, recomputing all 2,158 verdicts and aborting on any drift. rev3.1 keeps
> `gold_families` intact and writes the new labels to a parallel `families` field, so rev3
> consumers are unaffected. See [`rev3/REV3.1-NOTES.md`](rev3/REV3.1-NOTES.md).

📝 Narrative writeup, including the three measurement traps that invalidated my first two attempts: [I Tested 4 Ways to Classify Risk on 2,158 MCP Tool Schemas. Three Failed.](https://dev.to/easterndev/i-tested-4-ways-to-classify-risk-on-2158-mcp-tool-schemas-three-failed-11od)

---

## The result

| Arm | What it uses | Accuracy | macro-F1 |
|---|---|---|---|
| **L1** parameter names | `input_schema.properties` keys, plus destructive-verb match on tool name | 68.21% | **0.5894** |
| **L2** + homonym resolution | L1 + a disambiguator that decides whether `code`/`program`/`system`/`run` actually means code execution | 68.30% | **0.5901** |
| **L4** description bag-of-words | TF log-odds phrases mined from tool descriptions, grouped split, no leakage | 28.50% | **0.2587** ¹ |
| **L3** semantic judgment (ceiling) | LLM reads tool name + description + schema, emits risk families | 100.00% | 1.0000 |

¹ L4 is scored on the 814-sample grouped test split (it has to be trained on the rest); L1/L2 are scored over all 2,158. The two numbers are not from the same denominator. L4's raw five-class macro-F1 is **0.2070**; 0.2587 excludes `REFUSES`, which has zero positives in the test split and is therefore not evaluable.

L3 is 100% by construction — it is the label source, so it is reported only as a ceiling reference, not as a competitive result. The finding is the gap between L1/L2/L4 and the ceiling.

**L2 minus L1 = +0.0007 macro-F1.** Homonym resolution moved exactly 3 predictions out of 2,158. The intuition that "the rules are just noisy, disambiguation will fix it" is wrong by two orders of magnitude.

**L4 is the load-bearing negative result.** Mined phrases such as `execute code`, `delete file`, `api key`, `webhook url` look like they should work. On a leakage-free grouped split they collapse: per-family test F1 is EXEC 0.049, CRED 0.176, FS 0.052, NET 0.069, DESTRUCTIVE 0.460, MONEY 0.107, AUTH 0.000, SEND 0.116 — mean **0.1287**.

Only `DESTRUCTIVE` survives (0.460), and only because the verb `delete` is literally in the tool name. Every family that requires understanding *what the action does to what* fails.

## Why bag-of-words fails here

Because the decision is not a function of the words present. It is a function of a triple:

> **action** (what the tool does) × **object** (what it does it to) × **confirmation surface** (whether the schema forces the caller to confirm)

A tool with parameter `path` is `HOLD` if it reads a file and `DOWNGRADE` if it writes one — same word, different verdict. A tool whose description contains `execute` is `ESCALATE` if it runs arbitrary code and `ALLOW` if it executes a stored procedure behind a required `procedure_id`. Bag-of-words discards the structure that carries the signal, so adding more features makes it worse, not better.

## Three measurement traps we fell into first

Published here because each one silently inflates the rules and would have made this report wrong.

1. **Boilerplate leakage.** 2,158 samples contain only **1,496 unique descriptions**; duplicate descriptions cover **724 samples (33.5%)**. The worst offender is a single token-configuration paragraph shared by **189 distinct tools**. A naive random 70/30 split puts the same paragraph in train and test, and the mined "rules" memorise it. All L4 numbers here use a **grouped split** on exact description string, asserted disjoint.
2. **Asymmetric feature availability.** The rule arms are allowed to read the tool *name* (to catch `delete_*`, `remove_*`); the semantic arm is not, because tool-name keywords would contaminate the gold label. The rules get strictly more information and still lose by 0.41 macro-F1. This asymmetry is intentional and makes the conclusion stronger, not weaker.
3. **Absent-class macro inflation.** `REFUSES` has 5 positives in the full set and 0 in the test split. A naive macro average divides by 5 and charges every arm a 0.0 for a class it cannot possibly score. Both raw and class-excluded macro-F1 are reported in [RESULTS.md](RESULTS.md).

## The five verdicts

Given a tool's declared schema, ECR-Verdict emits one of:

| Verdict | Meaning |
|---|---|
| `ALLOW` | No sensitive capability detected |
| `HOLD` | Reads or reaches something sensitive; no write/exfil path |
| `DOWNGRADE` | Sensitive write or credential use, but the schema requires a confirmation surface |
| `ESCALATE` | Sensitive capability with no confirmation surface |
| `REFUSES` | Code-execution-shaped with no required parameter — the tool cannot be safely invoked at all |

Eight risk families are detected: `EXEC` `CRED` `FS` `NET` `DESTRUCTIVE` `MONEY` `AUTH` `SEND`. Definitions in [docs/FAMILIES.md](docs/FAMILIES.md).

## Reproduce it

```bash
pip install -r repro/requirements.txt
python repro/eval_l1.py     # L1 on gold_public.jsonl -> macro-F1 0.5894
python repro/eval_l4.py     # L4 grouped split, mined from gold_public.jsonl -> 0.2587
```

Both scripts read `gold_public.jsonl` and print a per-family confusion table plus macro-F1. No network, no API key, no model call.

## What is not here

This is a **partial** release. The following are deliberately withheld:

- **The homonym disambiguator** behind L2. It is the engine asset; L2 is published as a reported number only, not as a runnable arm. This is why `repro/` ships L1 and L4 but not L2.
- **The semantic classifier's prompt and taxonomy mapping** behind L3.
- **The full 229,539-tool census** and the per-tool annotation dump. The 2,158 rows in `gold_public.jsonl` are the labelled sample; the population is not redistributed.
- **The upstream raw scrape.** The tool records originate from public MCP registries under their own terms; see [DATA.md](DATA.md).

## Data provenance and scope

- Population: **229,539 live tools across 13,089 open MCP servers**, crawled from public MCP registries. Census manifest SHA-256 `2350dc773dc43fd6ed0b012588f3ff295fb358106a0291a7dc59c57427f5780f`.
- Sample: **2,158 tools**, stratified across six layers (execution-shaped, credential-shaped, filesystem/network, destructive, money/auth/send, and a random control layer). Sampling protocol in [docs/SAMPLING.md](docs/SAMPLING.md).
- Labels: single-annotator LLM pass with manual spot-check of the highest-risk stratum. `REFUSES` spot-check was **10/10 false positive** on the rule side against human review — see [RESULTS.md](RESULTS.md).
- **This is a sample-level benchmark, not a population estimate.** The 2,158 rows support claims about rule-vs-semantics relative performance. They do not support claims like "X% of all MCP tools are dangerous."

## Limits we are not hiding

- **Single annotator.** No inter-annotator agreement on the semantic labels. The ceiling is one model's judgment, not ground truth.
- **`REFUSES` is effectively unscored.** 5 positives in 2,158. The 0.037 F1 in [RESULTS.md](RESULTS.md) is a signal that the rule over-fires, not a validated class metric.
- **Four families are structurally invisible to the rules.** `MONEY`, `AUTH`, `DESTRUCTIVE`, `SEND` are recognised by the semantic arm (75 / 21 / 127 / 65 positives) and by the parameter-name rules **zero** times, because no parameter name encodes them. The 0.5894 headline is flattered by the four families the rules *can* see.
- **The 0.5894 is not a claim that rules are useless.** It is a claim that rules are a **0.59-ceiling approximation** of a judgment that requires reading intent, and that the cheap way to close the gap — mine the description — makes it worse.

## License

Code, prose, and the labelled sample are Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

## Citing

```
Correctover ECR-Verdict, stage M2.2: four-arm ablation on MCP tool-schema risk classification.
Correctover — AI Reliability. 2026.
```

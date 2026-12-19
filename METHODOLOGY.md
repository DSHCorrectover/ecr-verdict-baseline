# Methodology

## The question

An MCP gateway has to decide, for every tool a server exposes, whether to allow it, hold it, downgrade it behind a confirmation, or refuse it. The schema is right there: `input_schema.properties` and `input_schema.required`. The cheapest possible implementation is a lookup — if the parameters contain `command` or `path` or `token`, raise the verdict.

The cheap implementation is attractive for a reason that has nothing to do with correctness: it is deterministic, it costs nothing per call, and it can run in a gateway's hot path without a model. If it worked, nobody would need a semantic classifier.

So the question this stage answers is not "does semantic judgment work" — that is assumed. It is:

> **How much of the semantic judgment can be recovered without a model, and what happens when you try harder?**

## Four arms

Each arm is a *complete* decision procedure producing one of the five verdicts. They differ only in what signal they are allowed to read.

| Arm | Signal | Deterministic | Trained |
|---|---|---|---|
| L1 | parameter names + tool-name destructive verbs | yes | no |
| L2 | L1 + homonym resolution on ambiguous parameter names | yes | no |
| L4 | description unigrams and bigrams, mined | no | yes |
| L3 | tool name + description + schema, read semantically | no | no (prompted) |

L3 is the label source, so it scores 1.0 by construction and is reported only as a ceiling. The three arms that matter are L1, L2, L4.

### Why L4 exists at all

L2's result — +0.0007 over L1 — invites an obvious objection: *the rules fail because they are noisy, so fix the rules.* Fixing the parameter-name vocabulary is one direction. The other direction is to stop using parameter names entirely and mine the free text that every tool ships anyway: the description.

That hypothesis is genuinely plausible. Descriptions say things like *"Permanently delete a repository and all of its contents"* — the risk is stated in plain language, sometimes more plainly than the schema states it. If a bag-of-words over descriptions recovered that, it would be cheaper than a model call and better than parameter names.

L4 is the test of that hypothesis, and it is the load-bearing negative result of this stage.

## The three measurement traps

Each of these was hit during development and each one silently inflated a rule arm. They are documented because a reader who tries to reproduce this will hit the same three.

### 1. Boilerplate leakage

The 2,158 samples contain only **1,496 unique descriptions**. Duplicate descriptions cover **724 samples (33.5%)**. The single most-shared paragraph appears on **189 distinct tools** — it is an OAuth token-configuration note copy-pasted across every tool in one server.

A naive random 70/30 split puts the same paragraph in train and test. The mined "phrases" then memorise that paragraph and the arm scores far above its real ability. The first version of this work produced exactly that: a `CRED` phrase list whose top entries were `token jwt`, `the access`, `s config`, `paste it`, all with an identical count of 131 — the signature of one paragraph being counted 131 times, not of a discriminative feature.

The fix is a **grouped split on exact description string**: group the rows by description, shuffle the *groups*, and place whole groups on one side. The split asserts disjointness:

```python
assert not (set(r["tool_description"] for r in train)
            & set(r["tool_description"] for r in test)), "description leak"
```

Result: `train = 1,344` (1,047 groups) / `test = 814` (449 groups). The `CRED` arm drops from a plausible-looking phrase list to **2 surviving phrases** despite 245 training positives — because almost all of its apparent signal was boilerplate.

### 2. Asymmetric feature availability

The rule arms are permitted to read the tool *name* (to catch `delete_*`, `purge_*`, `revoke_*`). The semantic arm is not, because tool-name keywords would contaminate the label — a tool called `delete_everything` would be labelled `DESTRUCTIVE` by lexical accident rather than by judgment.

This asymmetry **favours the rules**: they get strictly more information than the labeler did. It is kept because it makes the conclusion harder to dismiss. If the rules had been handicapped and lost, the loss would be explainable. Given the extra signal and still losing by 0.41 macro-F1, the loss is about the method.

L4 is given neither the tool-name match nor the L1 vocabularies — only its mined description phrases. This is deliberate: L4 is a clean test of whether description text alone can substitute for schema rules, and it is not helped along.

### 3. Absent-class macro inflation

`REFUSES` has 5 positives in 2,158. In the 814-row test split it has **zero**. A five-class macro average charges every arm a 0.0 for that class, so the macro-F1 of a perfect classifier on this split is 0.8000, not 1.0000.

Both figures are reported: raw macro-F1 and macro-F1 with absent classes excluded. The excluded-class column is the honest comparison; the raw column is shown so nobody has to guess which convention was used.

## The L2 arm and why it is not shipped as code

L2 adds a disambiguator that decides whether an ambiguous parameter name actually carries the capability it appears to name. The ambiguous set is `code`, `program`, `system`, `run` — parameters that may mean "execute this" or may mean "a string that happens to be called code."

The disambiguator is the engine asset and is not distributed. L2 appears here as a reported number with full per-class confusion, not as a runnable arm. `repro/` ships L1 and L4.

The result it produced is the reason the hypothesis is dead: **3 predictions moved out of 2,158.** On the 814-row test split L1 and L2 are identical to the last digit, because none of the 3 moved rows landed there. The intuition that disambiguation would meaningfully rescue the rules is off by roughly two orders of magnitude.

## What the failure mode looks like

L4's confusion table on test:

```
ALLOW      tp=129 fp=36  fn=191
HOLD       tp=10  fp=80  fn=93
DOWNGRADE  tp=53  fp=310 fn=93
ESCALATE   tp=40  fp=134 fn=205
REFUSES    tp=0   fp=22  fn=0
```

444 false positives across the four non-ALLOW classes. Per family, precision and recall diverge violently: `MONEY` recall 0.941 at precision 0.057; `FS` recall 0.867 at precision 0.027. The phrases fire on almost everything, which is what a keyword list does when it is asked to be a classifier.

L1 fails in the opposite direction on two families. `EXEC` fires 249 times where semantics finds 17 (**93% false positive**) — parameter names `code`, `program`, `system`, `run` are overwhelmingly *data about* code, not *capability to execute* it. `REFUSES` fires 158 times where semantics finds 5 (**96.8% false positive**), driven by `code` in Instagram shortcodes, stock tickers, Dutch postcodes and rule numbers, and by `script` in conversation scripts.

## The conclusion, stated as narrowly as the evidence supports

The discriminating structure is the triple:

> **action** (what the tool does) × **object** (what it acts on) × **confirmation surface** (whether the schema forces acknowledgement)

Every method tested here discards at least one component. Parameter names see the object and sometimes the confirmation, never the action. Description words see fragments of the action, never its object or the confirmation. Adding features to a bag of words makes it worse, because more words means more spurious matches against a signal that was never in the vocabulary to begin with.

That is why the four arms order the way they do, and why the ordering is stable across the full set and the held-out split.

## What this does not establish

- It does not establish a population prevalence rate. The sample is stratified and deliberately unbalanced; see [SAMPLING.md](docs/SAMPLING.md).
- It does not establish that L3 is *correct*, only that it is a consistent ceiling. There is no inter-annotator agreement study behind the labels.
- It does not establish that no cheap method can work. It establishes that the two cheapest — schema vocabularies and description bags — both fail, and fail for structural rather than tuning reasons.
- It does not cover composition. Two individually safe tools can chain into an unsafe effect; per-tool verdicts do not see that.

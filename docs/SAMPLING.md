# Sampling protocol

## Population

**229,539 live tools across 13,089 open MCP servers**, crawled from public MCP registries. Census manifest SHA-256:

```
2350dc773dc43fd6ed0b012588f3ff295fb358106a0291a7dc59c57427f5780f
```

The population snapshot is fixed at that hash. Any re-run against a later crawl will produce different counts — MCP servers are added and removed continuously.

## Why a stratified sample instead of a random one

A uniform random sample of 2,158 from 229,539 tools would contain roughly 1 execution-shaped tool, 0–1 destructive tools, and essentially no `REFUSES` cases. The families that matter most for the ablation are exactly the ones that are rare in the population. A uniform sample would produce a benchmark where the interesting classes are unscorable.

So the sample is **stratified by pre-annotated risk shape, with a deliberate control split inside the benign class**. The resulting class balance is *not* the population balance, and is not intended to be.

## The six strata

| Stratum | n | Selection |
|---|---|---|
| `ESCALATE` | 500 | tools whose schema implies a sensitive capability with no confirmation surface |
| `DOWNGRADE` | 500 | sensitive capability, but the schema exposes a confirmation surface |
| `HOLD` | 500 | reads or reaches something sensitive; no write or exfil path |
| `ALLOW_DANGER_DESC` | 250 | benign tools whose **description contains a high-risk action word** |
| `ALLOW_CLEAN_DESC` | 250 | benign tools whose description does not |
| `REFUSES` | 158 | code-execution-shaped with no required parameter |
| | **2,158** | |

Sampling seed: `42`.

### Why `ALLOW` is split into two strata

This is the design decision that makes the L4 arm meaningful.

If `ALLOW` were a single stratum, "the description contains a dangerous word" and "the tool is dangerous" would be nearly indistinguishable in the sample, and a bag-of-words detector would look good for a reason that has nothing to do with detection quality. Splitting `ALLOW` into 250 danger-description and 250 clean-description tools creates a **direct contrast**: two groups that are identically benign but differ in surface vocabulary.

The L4 result is exactly the failure this stratum was built to expose. Across the benign population at large, **89,704 of 202,006 `ALLOW` tools (44.4%)** carry at least one high-risk action word in their description. Description text does not separate benign from dangerous — it separates *verbose* from *terse*.

## Resulting label distribution

```
ALLOW      1017    ESCALATE    383
DOWNGRADE   414    HOLD        339
REFUSES       5
```

Family positives: `CRED` 585 · `NET` 405 · `DESTRUCTIVE` 127 · `MONEY` 75 · `SEND` 65 · `FS` 46 · `AUTH` 21 · `EXEC` 17

Note that the stratum a tool was drawn from and the label it received are **not the same thing**. The strata are a sampling instrument built from pre-annotation heuristics; the labels come from the semantic pass. Tools drawn from `ESCALATE` do land as `ESCALATE` in 383 cases, but the stratum counts (500 / 500 / 500 / 158) and the label counts (383 / 414 / 339 / 5) differ because the heuristic that built each stratum was wrong some of the time. That disagreement is itself a measurement of how bad the heuristic is.

## What this sample can and cannot support

**Can:**
- Relative comparison between methods on the same rows (the point of the ablation)
- Per-family error analysis, since every family except `REFUSES` has enough positives to compute precision
- Statements of the form "method M fails on family F"

**Cannot:**
- Population prevalence estimates. `ESCALATE` is 17.7% of the sample and 1.28% of the population. **Do not** read a rate off this sample and apply it to all MCP tools.
- Any claim about which specific servers or vendors are dangerous. The sample is a measurement instrument, not a disclosure.

## Labelling

Each sampled tool was annotated by a single LLM pass reading tool name, description, and `input_schema`, emitting the set of risk families present. The verdict was then computed by the published mapping in [FAMILIES.md](FAMILIES.md), not chosen by the annotator.

Consequences of single-annotator labelling, stated plainly:

- **No inter-annotator agreement figure exists.** The ceiling in the ablation is one model's judgment, not ground truth.
- The highest-risk strata were manually spot-checked. The `REFUSES` stratum was checked and the rule arm was found to be **10/10 false positive** — the rules, not the labels, were wrong.
- Families with few positives (`EXEC` 17, `AUTH` 21) have wide error bars on any per-family metric. Treat their F1 values as directional.

## Known sample defects

- `REFUSES` at 5 labelled positives cannot support a class-level metric. Reported for completeness, excluded from the class-excluded macro average.
- The strata are built from vocabularies that overlap the L1 arm's vocabularies. This **favours L1** — it is scored on a sample selected partly by its own signal. L1 still reaches only 0.5894. The bias direction makes the negative conclusion stronger, not weaker.

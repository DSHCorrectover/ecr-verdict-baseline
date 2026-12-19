# Handoff — M2.2 public labelled sample

**Handoff ID:** `data-handoff-M2.2`
**Date:** 2026-12-20
**Repo:** `DSHCorrectover/ecr-verdict-baseline`
**Ingest target:** `G-Trusted-Data-Center` (owner-side working area)

This file is the anchor for handing the 2,158-row public labelled sample out of the private working set and into the data centre. GitHub is the transfer bus; the two working areas do not share a filesystem.

## The artifact

| | |
|---|---|
| Canonical file | `gold_public.jsonl` |
| Handoff alias | `dataset.jsonl` (same bytes, different name — see below) |
| Rows | **2,158** |
| Bytes | 1,580,686 |
| SHA-256 | `b5163bd56829bf612d7cc816050dd385d50625e66aac55e751e6860d3632bb3a` |
| License | Apache-2.0 (annotation artifact; upstream tool records keep their publishers' terms) |
| Upstream tag | `M2.2` |

Machine-readable twin: `handoff-m2.2.manifest.json` — same facts plus field list and label distributions.

## Name mapping

The file in this repository is `gold_public.jsonl`. It is referred to as `dataset.jsonl` in handoff conversations. They are the same bytes. Do not rename the repository file — sixteen references across `DATA.md`, `README.md`, `RESULTS.md`, `docs/`, and `repro/` point at the current name, and the `M2.2` tag is pinned to it.

If an ingest step expects `dataset.jsonl`, resolve it at ingest time rather than in git:

```bash
git clone https://github.com/DSHCorrectover/ecr-verdict-baseline.git
cd ecr-verdict-baseline
git checkout data-handoff-M2.2

ln -s gold_public.jsonl dataset.jsonl     # or: cp gold_public.jsonl dataset.jsonl

sha256sum gold_public.jsonl
# expect b5163bd56829bf612d7cc816050dd385d50625e66aac55e751e6860d3632bb3a
```

## What is in the 2,158 rows

One JSON object per sampled tool. Fields: `id`, `tool_name`, `tool_description`, `param_names`, `required`, `gold_families`, `gold_verdict`, `stratum`.

Verdict distribution:

| Verdict | Rows |
|---|---|
| ALLOW | 1,017 |
| DOWNGRADE | 414 |
| ESCALATE | 383 |
| HOLD | 339 |
| REFUSES | 5 |
| **Total** | **2,158** |

Stratum distribution (a sampling key, **not** a label — it comes from a pre-annotation heuristic and frequently disagrees with `gold_verdict`; that disagreement is part of the measurement):

| Stratum | Rows |
|---|---|
| ESCALATE | 500 |
| DOWNGRADE | 500 |
| HOLD | 500 |
| ALLOW_DANGER_DESC | 250 |
| ALLOW_CLEAN_DESC | 250 |
| REFUSES | 158 |

Family distribution (a row may carry more than one): CRED 585, NET 405, DESTRUCTIVE 127, MONEY 75, SEND 65, FS 46, AUTH 21, EXEC 17.

## What is deliberately not here

The 2,158 rows are the only data authorised to leave the private working set. Staying internal, permanently:

- the full 229,539-tool census and the per-tool annotation dump
- every intermediate state of the pipeline
- the homonym disambiguator behind arm L2
- the semantic classifier prompt and taxonomy mapping behind arm L3
- the upstream raw scrape bundle

This boundary is set by the core-protection criterion, not by convenience. It does not relax as the handoff proceeds.

## Verification

```bash
sha256sum -c SHA256SUMS
```

Every file listed in `SHA256SUMS` must report `OK`. If `gold_public.jsonl` fails, stop — the handoff is void and the discrepancy is the finding.

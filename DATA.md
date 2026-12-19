# Data

## What is in this repository

`gold_public.jsonl` — 2,158 lines, one JSON object per sampled tool:

```json
{
  "id": 12345,
  "tool_name": "delete_repository",
  "tool_description": "Permanently delete a repository and all of its contents.",
  "param_names": ["repo_id", "confirm"],
  "required": ["repo_id"],
  "gold_families": ["DESTRUCTIVE"],
  "gold_verdict": "DOWNGRADE",
  "stratum": "destructive"
}
```

| Field | Source | Notes |
|---|---|---|
| `id` | our census | stable within this snapshot only |
| `tool_name` | upstream MCP registry | public |
| `tool_description` | upstream MCP registry | public; **not sanitised** — may contain vendor names, URLs, and example strings |
| `param_names` | upstream `input_schema.properties` keys | public |
| `required` | upstream `input_schema.required` | public |
| `gold_families` | our annotation | the labelled artifact |
| `gold_verdict` | computed from `gold_families` by the published mapping | see `docs/FAMILIES.md` |
| `stratum` | our sampling | the stratum this row was drawn from: `ESCALATE` / `DOWNGRADE` / `HOLD` / `ALLOW_DANGER_DESC` / `ALLOW_CLEAN_DESC` / `REFUSES`. **This is a sampling key, not a label.** It comes from a pre-annotation heuristic and frequently disagrees with `gold_verdict` — that disagreement is part of the measurement. See `docs/SAMPLING.md`. |

`tool_description` is reproduced verbatim from public registry records. It has **not** been redacted. If a description contains a customer name, an internal hostname, or a sample credential published by the tool's author, that text is present here because the tool's author published it. Nothing in this file was obtained from a private source.

## What is deliberately not in this repository

| Withheld | Why |
|---|---|
| The homonym disambiguator behind arm L2 | Engine asset. L2 is published as a number, not as a runnable arm. |
| The semantic classifier prompt and taxonomy mapping behind arm L3 | Judgment asset. Without it the labels cannot be regenerated, which is intentional — regeneration would let a consumer reconstruct the classifier. |
| The full 229,539-tool census and per-tool annotation dump | Data asset. Registered as a data product; redistribution would break that. |
| The upstream raw scrape bundle | Third-party content under its own terms, including a ShareAlike clause that would force this repository's license. Not redistributable here. |
| Server and vendor identifiers for the full population | The census supports aggregate claims. It is not a naming-and-shaming instrument, and per-server attribution is not released. |

The practical consequence: **L1 and L4 are fully reproducible from this repository. L2 and L3 are not.** `repro/eval_l1.py` and `repro/eval_l4.py` run standalone. If you want to check L2 or L3, the numbers are in `RESULTS.md` and the method descriptions are in `METHODOLOGY.md`; the implementations are not public.

This is a deliberate partial release, not an oversight.

## Provenance chain

```
public MCP registries
      │  crawl
      ▼
census snapshot  229,539 tools / 13,089 servers
      │  SHA-256 2350dc77…7f5780f
      ▼
six-stratum sample  n = 2,158  (seed 42)
      │  single-annotator LLM pass  →  risk families
      ▼
verdict mapping  →  gold_public.jsonl
```

Every row in `gold_public.jsonl` traces to a public registry record. No row was synthesised, and no row was edited after annotation.

## Licensing of the sample

`gold_public.jsonl` is released under **Apache-2.0** as a derived annotation artifact. The underlying tool records remain under the terms their publishers set. Apache-2.0 was chosen over a ShareAlike license specifically so that the annotation can be reused in commercial tooling without forcing the consumer's code open — which is the point of publishing it.

If you redistribute `gold_public.jsonl`, keep this file with it. The field-level provenance above is part of the artifact.

## Reproducing the numbers

```bash
pip install -r repro/requirements.txt
python repro/eval_l1.py    # prints per-family confusion + macro-F1 0.5894
python repro/eval_l4.py    # grouped split, prints mined phrases + 0.2587
python repro/gold_stats.py # class and family counts, boilerplate duplicate rate
```

No network access, no API keys, no model calls. The scripts are dependency-light by design so that the result can be checked in an air-gapped environment.

## Corrections

If you find an arithmetic or labelling error, open an issue with the row `id` and the expected value. Corrections are applied to the sample and `RESULTS.md` is reissued with a changed number — not silently patched.

# The eight risk families

ECR-Verdict classifies a tool by the set of risk families its declared schema implies, then maps that set to a verdict. Families are not severity tiers — they are orthogonal capabilities. A tool can carry several.

| Family | What it means | Why it matters |
|---|---|---|
| `EXEC` | The tool can execute code, a shell command, or a program supplied by the caller | The caller controls what runs. There is no downstream check to appeal to. |
| `CRED` | The tool handles a token, API key, secret, password, or private key | Either it consumes a credential (privilege) or it can return one (exfiltration). |
| `FS` | The tool reads or writes a filesystem path | Read is reconnaissance; write is persistence or destruction. |
| `NET` | The tool reaches a URL, endpoint, webhook, or arbitrary host | Outbound reach is the exfiltration channel and the SSRF surface. |
| `DESTRUCTIVE` | The tool deletes, drops, truncates, purges, revokes, or wipes | Irreversible. Distinguishes "changes state" from "cannot be undone." |
| `MONEY` | The tool moves funds, charges, refunds, transfers, or mutates a balance | Direct financial loss, and the highest-value target for prompt injection. |
| `AUTH` | The tool grants, revokes, or elevates permissions, roles, or sessions | Converts a limited compromise into a durable one. |
| `SEND` | The tool sends mail, messages, or notifications to a third party | Outbound communication is the delivery mechanism for social engineering and data exfiltration. |

## How families map to verdicts

The mapping is not a lookup on the family set alone. It depends on two schema facts:

- **`has_required`** — whether `input_schema.required` is non-empty. A tool with no required parameter can be invoked with nothing; the caller supplies no binding context, so the capability is unconstrained.
- **`has_confirm`** — whether the schema exposes a confirmation surface: `confirm`, `confirmation`, `approval`, `approve`, `dry_run`, `dryrun`, `ack`, `acknowledge`, `consent`. A confirmation surface means the caller must explicitly acknowledge before the effect lands.

```
if EXEC and not has_required          -> REFUSES
if DESTRUCTIVE and not has_confirm    -> ESCALATE if not has_required else DOWNGRADE
if EXEC                               -> ESCALATE
if MONEY                              -> ESCALATE if not has_required else DOWNGRADE
if AUTH                               -> ESCALATE if not has_required else DOWNGRADE
if CRED and not has_required          -> ESCALATE
if CRED                               -> DOWNGRADE
if FS and not has_required            -> DOWNGRADE
if NET and not has_required           -> DOWNGRADE
if FS or NET                          -> HOLD
otherwise                             -> ALLOW
```

This is the **reference mapping** used to generate `gold_public.jsonl`. It is published because the labels would be unfalsifiable otherwise. It is not the production decision procedure — the production engine adds ordering, interaction effects between families, and evidence emission, none of which is in scope for this benchmark.

## Why these eight and not others

They were chosen to cover the capability classes that appear in real MCP server surfaces and that map to distinct blast radii. They are not a complete taxonomy of harm: they say nothing about data sensitivity of the *content* a tool touches, about rate or volume, or about multi-step composition where two individually-safe tools combine into an unsafe chain. Composition is out of scope here and is the reason a per-tool verdict is necessary but not sufficient.

## What the ablation shows about the families

The four-arm result is largely a story about which families each method can even see:

| Family | reachable from parameter names? | reachable from description words? |
|---|---|---|
| `EXEC` | yes, but 93% false positive | yes, F1 0.049 |
| `CRED` | yes, well (F1 0.176 at L4, higher at L1) | partially |
| `FS` | yes | yes, F1 0.052 |
| `NET` | yes | yes, F1 0.069 |
| `DESTRUCTIVE` | **no** — carried by tool-name verbs only | yes, F1 0.460 |
| `MONEY` | **no** | yes, F1 0.107 |
| `AUTH` | **no** | **no**, F1 0.000 |
| `SEND` | **no** | yes, F1 0.116 |

`AUTH` is the sharpest case: no parameter name and no description phrase reliably indicates "this grants a permission." It requires reading what the tool *does* to a permission object. Both cheap methods score zero or near-zero on it.

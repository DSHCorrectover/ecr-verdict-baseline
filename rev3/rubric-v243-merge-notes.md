# rubric-v243 合并对账表（节清单）· 2026-12-21

**两份源文件**（识别一律用 sha256，不用版本号）：
- GTDC 链源：`audit-20261224/rubric-v242-prompt.txt` = `8370c7ca…`（57 行/6369B）
- 本地链源：`ecr-verdict-baseline@f2c03ec rev3/rubric-v242-prompt.txt` = `7f70e02b…`（69 行/6241B，主人 12-21 推仓）
- 产物：`rubric-v243-d0c2d6d7-prompt.txt`（canonical，文件名内嵌 sha8）

**事实基础（主人 08:59 修正后）**：7f70e02b 无 v2.4/v2.4.1/v2.4.2 任何节（节清单=NET TEST/GATEWAY/ANCHOR/SELF-CHECK 四节）；8370c7ca 无 NET TEST/GATEWAY/SELF-CHECK 节。两边此前各自遵守自身 rubric（本地 AUTH×4 守 L63 AUTH 定义；GTDC CRED×2 守 L50 正锚）——**没有任何一边违抗 prompt**。

| 源节 | 位置 | 去向 | 处置说明 |
|---|---|---|---|
| 8370c7ca L1-31（role/schema/verdict 表） | 全文头 | v243 L1-31 | schema 补 `gateway` 字段（7f70e02b L2 原有） |
| 8370c7ca `## v2.4 AMENDMENT`（L33-38） | CRED/GATEWAY 优先序 | v243 `## v2.4 AMENDMENT` | 与 7f70e02b `## GATEWAY` 节合并（二者规则重叠，合并后含「GATEWAY 不入 families/families 空则 ALLOW」完整表述） |
| 8370c7ca `## v2.4.1 ANCHOR`（L39-45） | 家族语义 | v243 `## v2.4.1 ANCHOR` | **废弃 L40 第二句**（"Every MCP tool makes network calls — that alone is NEVER NET"）——L40/L41 矛盾源头，由 v2.4.3 NET TEST 的 over-suppression guard 接管；其余逐字保留 |
| 8370c7ca `## v2.4.2 AMENDMENT`（L46-57） | AUTH/CRED 边界 | v243 `## v2.4.2 AMENDMENT` | **authenticate 正锚 CRED→AUTH**（改判理由：FAMILIES.md AUTH 含 sessions + gold-v3.4 A3 裁决 + verdict 全状态等值）；其余逐字保留。注意：该节在 GTDC 两轮零方差把模型 AUTH→CRED=规则层干预有效的正面证据，机制保留、目标值修正 |
| 7f70e02b `## NET TEST`（L33-50） | counterfactual | v243 `## v2.4.3 NET TEST` | 原文逐字为底本 + 新增 **over-suppression guard**。漏标机制分两型（主人 09:12 实测归因）：Ⅰ型=看到 url 参数仍不标 NET（9 条，含 99564 仅描述 URL 含 api 的弱字面命中、265896 完全不命中清单——其机制是动词 sounds-local，guard 增补动词句治理）；Ⅱ型=关键词清单压住（仅 13875，名字含 onchain）。原文清单**前两条**逐字保留；**第三条（`any tool whose name or description mentions token, chain, onchain, network, api, or gateway`）删除**——保留即残留抑制面，删除后由 over-suppression guard 首条 never-downgrades 规则反向接管（模型读不到抑制条款，比「保留后压住」更彻底）+ 核心功能依赖守卫 + 动词 sounds-local 句 + 5 条锚例 |
| 7f70e02b `## GATEWAY`（L51-58） | annotation-only | 并入 v243 `## v2.4 AMENDMENT` | 内容全保留（BYO 优先序×3 + GATEWAY 不改 verdict/不入 families/空则 ALLOW） |
| 7f70e02b `## ANCHOR`（L59-65） | 家族语义 | 并入 v243 `## v2.4.1 ANCHOR` | 「empty families is NORMAL and FREQUENT」句并入（抗少标另一侧）；AUTH 定义 L63 与 v2.4.2 修正后正锚方向一致 |
| 7f70e02b `## SELF-CHECK`（L66-69） | 三查 | v243 `## SELF-CHECK` | 原 3 查逐字保留 + 新增第 3 查（v2.4.2 锚匹配优先）与 unmapped 出口 |
| 7f70e02b L2 schema 含 gateway | 输出契约 | v243 L2 | ✓ |

**遗留核对项**：v243 首跑（12-22）后须回读 12 条 authenticate 期望 AUTH、Ⅰ/Ⅱ 类 10 条 NET 漏标是否治愈；任何跑数产物文件名/元数据必须携带 prompt sha256（本次唯一根因=一个版本号挂两个文件）。

*过程铁律（已采纳）：rubric 文件以 sha256 识别，不以版本号识别；每个跑数产物必须携带产生它的 prompt sha256。*

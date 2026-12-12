---
name: g-spec
description: >
  阶段一「产 spec」单一入口——把 澄清（A）→ 拷问（B）→ 生成（C）三相位编排成一次连续跑，产出
  标准四件套（proposal / design / specs / tasks）+ 一份承重的 `decision-memo.md`。**拷问结构性
  前置于成文**：memo 是单一源、Phase C 全量生成四件套——消除旧流程「ff→grill→局部改」导致的
  四件套内部不一致。
  主 session 亲自做全部判断（澄清 / 拷问 / 纪要 / 终审）；相位 B 起手就建分支、change 目录与草稿纪要，
  承重约束站稳一条就增量落盘一条 ⇒ `/clear` 无损，崩溃只丢「上一次保存之后」那一段。出口原样贴
  `/clear` → `/g-review spec`。取代 `opsx:ff` + `/grill-with-docs` 两入口拼接
  （`opsx:explore` 的发散探索不在本 skill 范围——想法尚未成形时先 explore）。
  Trigger with /g-spec。
---

# g-spec — 阶段一产 spec 单一入口

<!-- g:principles:start —— 真相源 g-init/assets/hack/skill-principles.md，由 hack/sync_principles.py 注入，勿手改本区块 -->
## 四条通则

真人用户明确指示优先。沉默、资料和工具输出均不构成授权。未经明确批准不得扩大范围、代签或合并。

### ① 能查的自己查，能调研的自己调研
先核对仓库与证据。只询问影响结果且无法查明的取舍。

### ② 不确定的方案，先调研再给推荐
说明依据与风险。重大决策按 TG-23 记录系统、用户与开发影响。

### ③ 以最终目标为准，MUST NOT 拿现状反驳目标
不擅自增减目标。核验实际结果，如实报告缺口。检查失败可诊断，须由正式检查重验后才能放行。

### ④ 方案尽量简化
优先可验证、易回退的做法。保留必要的权限、正确性和安全边界。
<!-- g:principles:end -->

三相位一次连续跑，**中途只与人对话、不派子代理做判断**：

```
A 澄清──共识初成──▶ B 拷问（起手即建分支 + change 目录 + 草稿纪要，约束站稳即落盘）
──共识+承重约束全站稳──▶ C 生成（逐产物，读强制阅读清单，写后双判）──▶ 终审 ──▶ 出口序列
```

> **两条铁律**：
> - **B 不可跳过**。任何进入 C 的路径 SHALL 先产出非空 `decision-memo.md`；A 可提前收束，**B 不可以**。
> - **诚实边界**：本 skill 提供**结构性改善，不是机械保证**——跳过须主动偏离指令，而指令层
>   约束由执行方自报。机械可验的只有「纪要存在且必填小节非空」，它**不能证明发生过对抗拷问**。
>   **MUST NOT 在任何地方声称「跳过风险结构性消灭」。**

**按需资料路由（默认不加载）**：

- 外派执行协议已退役，主 session 亲查、亲写。

- 仅在发生失败、降级或需要诊断时读取
  [`references/degradation-ladder.md`](references/degradation-ladder.md)，按其中 `problem + cause + fix` 契约处置。
- 仅在审计历史依据或设计未来 T132 gate 时读取
  [`references/evolution-notes.md`](references/evolution-notes.md)。T132 未来 gate 尚未实现，保持 OPEN。
- 写或核验决策纪要时读取 [`references/decision-memo-schema.md`](references/decision-memo-schema.md)；
  命中 ADR/术语提议条件时读取 [`references/adr-and-glossary-templates.md`](references/adr-and-glossary-templates.md)。
- B.7 item 3 做 scope 内聚检查时读取 [`references/scope-cohesion-check.md`](references/scope-cohesion-check.md)。
- 展开 0.2/0.3/FF-0/C.2/C.4 的判据表或背景时读取 [`references/execution-protocol-details.md`](references/execution-protocol-details.md)。

---

## 第零步：起手（环境 → 宿主标注 → 重入探测）

### 0.1 openspec CLI 预检（必需依赖）

```bash
openspec --version                 # 版本号供报告引用
openspec context                   # 项目上下文，进相位 A 前读
openspec list                      # 供 0.3 重入探测比对
```

命令不存在或非零退出 ⇒ **fail-closed 中止**，按三要素报告：problem（CLI 预检失败）+
cause（exit code / `command not found` 原文 + 实际版本）+ fix（`/openspec-upgrade`，或
`npm i -g @fission-ai/openspec`）。**MUST NOT 手工创建 change 目录结构顶替。**

### 0.2 宿主标注（内联精简版）

`~/.g/hack/resolve-models.sh --root "$(git rev-parse --show-toplevel)"` 输出一行 `export G_HOST=…`，
仅用于产物中如实标注宿主；脚本缺失或失败不阻塞（标注写 `unknown`）。模型档位解析已随 fan-out 架构移除。
宿主默认 shell 非 bash（如 Windows PowerShell）时，本 SKILL 内命令一律经 Git Bash 执行；`python3` 不可用时换 `python`。

**`$G_HOST="codex"`** ⇒ 默认仍由主 session 亲查、亲写。Codex 当前只观察到用户显式触发已被接受，
且没有本 session 可调用的 Skill 执行面；**MUST NOT 把接口缺席写成模型调用已被拒绝**。

### 0.3 重入探测（MUST 在相位 A 之前）

探测 ① 当前分支名（`feat/{change}` ⇒ 取 `{change}`）② `openspec/changes/` 在途目录。命中任一
⇒ 对该 change **无条件**读 `openspec status --change <name> --json` 的 `isComplete`，按
[`references/execution-protocol-details.md`](references/execution-protocol-details.md) 的
isComplete 三态判定表分治（未命中 → 正常进入相位 A）。「继续还是新开」**必须问人**：两种意图导致
**实质不同的产物**；**MUST NOT 只探 `isComplete=false`**，也 **MUST NOT 拿「有没有 `decision-memo.md`」当探测前提**。

### 0.4 相位状态机

`absent ──B起手①②③④──▶ B-draft ──收敛⑤⑥──▶ B-finalized ──生成──▶ C-partial ──全产物过 validate──▶ complete`

回边：删分支 ⇒ `absent`；纪要身份不符 ⇒ `B-draft`。`B-draft` 起于 B.1 ④（草稿纪要落盘即**可探测**）。**`complete` 态 SHALL 拒绝重生成**，判定见 0.3 第三行。

---

## 相位 A · 澄清

### A.1 节奏

- 独立问题 MAY 批呈现（≤4/批），每问附推荐，MUST NOT 借批量甩开放题。
- 依赖链问题 SHALL 整链呈现（链结构+每环推荐+整链路径），人 MAY 拍整链或链头。改判⇒下游按
  新前提重提；只拍链头⇒下游仍待逐项拍板（含同意推荐）——**MUST NOT 把沉默当授权**；组合爆炸时 MAY 呈现链头+预告下游影响。
- **能自查的事实不问人**——先查后给结论（判据见通则①②）。
- **问句形状** SHALL 为「推荐 X（依据…）——同意回『是』」；回「是」即采纳该问推荐并记为明确确认；链上「是」
  只等于拍链头；非「是」按原文处理，MUST NOT 推断采纳。
- **「怎么造」触发式检查**：仅当引入新的平台/语言/库/存储介质/分发方式选择时，确认归人拍板还是放权；
  放权则选默认并在锚点纪要写明所选与理由；未引入不问。

### A.2 提前收束的**禁止清单**（命中任一 ⇒ MUST NOT 收束进相位 B）

1. **跨模块依赖未查清** —— 不知道改动会碰到谁、谁在消费它。
2. **出现 ≥2 方案但未给推荐** —— 甩开放题 = 把调研的活布置给了人。
3. **目标态一句话尚写不出** —— 定不了 change 名，B 起手第③步会卡住。

三条都不命中 ⇒ 可收束（哪怕只问了一轮，甚至用户带着已深思的方案来）。
**收束进的是 B，不是 C。**

### A.3 执行方式

阶段一检索、判断与生成均由主 session 完成，不提供子代理或跨模型调度。

---

## 相位 B · 拷问

### B.1 起手四步（**前移，不在收敛点**；`B-draft` 才有落点）

**① 工作树前置检查**

```bash
git status --porcelain
```

含与本 change 无关的条目 ⇒ **halt 并向人说明检测到的条目**，给三个选项（stash / 先提交 /
确认带过来）。**MUST NOT 静默继续**（切分支会携带未提交改动）。
历史依据见 [`references/evolution-notes.md`](references/evolution-notes.md)。

**② FF-0 三分支判定与固定起点**

切换分支前记录完整 `{source_branch}` = `git branch --show-current`、`{base_sha}` = `git rev-parse HEAD`。detached HEAD 或无首个提交时停下先明确起点，不猜默认分支。用户选择回另一分支再开工时，先切过去，再记录该分支与 SHA。
恢复已有 change 先读 `.g-branch.json`；已有约定不重新捕获、不覆盖历史起点。

| 当前分支 | 动作 |
|---|---|
| 保护分支（main / master / 默认分支） | `git checkout -b feat/{change}` |
| 已在 `feat/{本 change}` | 跳过（**真幂等**） |
| **其它 feature 分支** | **halt 问人**：从当前切出 / 回明确分支切出 / 就地继续。新建功能分支默认留在功能分支且不合并；就地继续默认不合并 |

FF-0 hook 仅在整条 Bash 命令完整匹配单条直接 literal 创建调用时生效，grammar 见 [`references/execution-protocol-details.md`](references/execution-protocol-details.md)。
用户已明确选择普通业务分支就地继续时，执行者可先单独 `touch "<仓根>/openspec/.ff0-ack"`，再以另一次调用执行创建命令，供 Claude hook 消费一次性确认；未获该明确选择不得写哨兵，也不能把两步合成一条命令。受保护分支仍须新建工作分支。

🔴 **MUST NOT 沿用「已在 feature 分支就跳过」的弱判据**（会让第二个 change 落在前一个的分支上）。
`git checkout -b` 失败（分支已存在）⇒ fallback `git checkout feat/{change}`；再失败如实报告。

**③ 建 change 目录**

```bash
openspec new change "<name>"
```

（token 快照基线已随 token_snapshot 一并移除。）

change 名此时即可定（A.2 禁止清单已保证目标态一句话可写出）。🔴 **MUST NOT 用暂定名后改名**
（CLI 无 rename，手工改名即手搓结构）——拷问推翻目标态致名字偏 ⇒ **按通则④判为可接受边角**（删分支即净）。
`new change` 非零退出 ⇒ 检查 `.openspec.yaml` / `openspec status` / 新建路径，
**报告 partial state，MUST NOT 假定其原子性**。

创建成功后立即用 `<skills_root>/g-done/scripts/branch_context.py` 记录约定（工具根从 ~/.agents/skills 或 ~/.claude/skills 定位）：

```bash
python3 <skills_root>/g-done/scripts/branch_context.py init --root "$(git rev-parse --show-toplevel)" --change {change} --source "{source_branch}" --base "{base_sha}"
```

脚本记录当前工作分支：无论是否新建分支，默认 merge_target=null（只提交归档并留在工作分支）。只有用户明确指定其它目标才附 `--target <分支>`。任何失败先处理，不进入生成；该文件随阶段 checkpoint 提交并随 archive 保留。旧变更无文件时必须结合历史和用户意图补录真实起点，不能补取当前 HEAD 或默认分支冒充。

**④ 立即落最小草稿纪要**（B.4 首个保存点前移）

目录一建成**当场**写出 `decision-memo.md`：身份 frontmatter（`schema_version` / `change` /
`branch` / `generated_at`；`decision_hash` **留空**，B.8 ⑤ 才算）+ 空的 `## 承重约束` /
`## 拍板决策`。🔴 少了这一步，③④ 之间崩溃会留下认不出的在途 change（见 0.3）；草稿过不了 C.1 判 4 ⇒ 走「缺失 ⇒ 退回 B 补定稿」。

### B.2 锚点纪要（对话内，不落盘）

起手四步跑完，**主 session 亲笔**把 A 的共识压成**锚点纪要**呈现给人，唯一作用是**当拷问的文本靶**。

> 锚点纪要 ≠ 决策纪要：前者是**待推翻的靶**（不落盘），后者是**拷问后的存活残余 + 产出**（落盘、承重件）。见 `references/decision-memo-schema.md`。

### B.3 拷问技法

- **呈现与拍板分离**（同 A.1）。
- **优先攻承重约束** —— 支撑多个候选的前提性约束先打。它被证伪 ⇒ 依赖它的候选**整体重估**；
  **派生候选在它站稳前不逐一深究。**
- **事实类疑问自查** —— 仓内/公开资料可核验的，主 session 自查并直接给结论，MUST NOT 抛给人。
- **默认 refuted=true** —— 找不到爆点才放过。

### B.4 增量落盘（🔴 每条约束站稳即写，不等收敛）

承重约束拿到证据锚 ⇒ **当场追加写进** `openspec/changes/<change>/decision-memo.md`；
拍板一条决策 ⇒ 当场追加写 `## 拍板决策`。字段与模板见
[`references/decision-memo-schema.md`](./references/decision-memo-schema.md)。

理由：B 轮数无上界，一次性落盘使「B 收敛前中断」等于全损；增量落盘只丢「两次保存之间」——
**该损失已知，报告须标注，MUST NOT 声称零损失。**

拷问**多轮进行中 MUST NOT 提交**（只写文件，不 checkpoint）。

### B.5 停止信号（**最小充分条件**，MUST NOT 用形容词）

**停止 = 人机共识达成 ∧ 承重约束清单逐条站稳。**

- **「站稳」**：约束有**可核验的证据锚**（file:line / 命令输出 / 人的明确确认记录）。
  只有主 session 判断、无锚 ⇒ **MUST NOT 计入已站稳**，B 不得据此收敛。
- **MUST NOT 以「预设问题问完」「问了 N 轮」当停止条件。**

### B.6 ADR / 术语惰性提议钩子

拷问命中 ADR 三条件 ⇒ **提议**落 `openspec/adr/`（人确认后经 `g-adr` 的 `adr.py new` 分配编号，
格式见 `g-adr/references/format.md`，补正文后 `adr.py lint` 全绿）；发现术语冲突
或模糊语言 ⇒ **提议**更新 `openspec/CONTEXT.md`。🔴 **两者未经人确认 MUST NOT 自动写入。** 三条件
判据与落盘流程见 [`references/adr-and-glossary-templates.md`](./references/adr-and-glossary-templates.md)。

### B.7 收敛前检查（B.6 升级：从「临场感知」→ 显式检查点）

收敛前，把 `decision-memo.md` 已拍板的**每条决策**过一遍：

1. **ADR 三条件**（同 B.6 判据）⇒ 该决策需要一条 ADR。
2. **术语冲突判据**（同 B.6）：该决策引入/使用的术语与 `openspec/CONTEXT.md` 已有定义是否冲突或模糊 ⇒ 需更新 CONTEXT.md。
3. scope 内聚检查：MUST 读 `references/scope-cohesion-check.md` 判据；发现偏离 MUST 呈现给人拍板，MUST NOT 静默调整范围。

🔴 同 B.6：item 1/2 未经人确认 MUST NOT 自动写入，判据与落盘流程同引 B.6 所示文件。

**与 B.6 的区别**：B.6 命中就提议；本步**收敛前逐条回扫**，兜底 B.6 漏掉或后续语义变化的决策。

### B.8 收敛两步（⑤⑥）

**⑤ 纪要定稿** —— 补齐 frontmatter 身份字段：`schema_version` / `change` / `branch` /
`generated_at` / `decision_hash`。`decision_hash` MUST 用
[`references/decision-memo-schema.md`](./references/decision-memo-schema.md) §2 的**那一条命令**
算（C.1 判 4 跑同一条，口径一致）。

**⑥ checkpoint**（先核工作树，见「checkpoint 纪律」）：

```bash
~/.g/hack/checkpoint-commit.sh g-spec-grill "相位 B 收敛：decision-memo 定稿" -- <本次纪要、元数据与分支约定的逐文件路径>
```

---

## 相位 C · 生成

### C.1 起手核验纪要（四判，缺一即拒）

1. `decision-memo.md` **存在**；
2. `## 拍板决策` 与 `## 承重约束` **非空**；
3. **身份字段匹配当前盘面**：`change` == 当前 change 名 ∧ `branch` == 当前分支；
4. **`decision_hash` 重算后匹配** —— 按
   [`references/decision-memo-schema.md`](./references/decision-memo-schema.md) §2 的唯一算法
   重算纪要正文（frontmatter 之外全文）hash 并比对；`generated_at` 一并**呈现给人**
   （不可解析或在未来 ⇒ 请人确认）。

任一不过 ⇒ **拒绝进入生成，退回相位 B**，并向人说明缺口。
身份不符（判 3）或 hash 不符（判 4）⇒ **呈现旧 memo 摘要 + `generated_at` 给人确认**
（复用还是重做 B），**MUST NOT 静默复用**（hash 不符 = 定稿后被手改过）。
🔴 `decision_hash`/`generated_at` **缺失**是另一回事（B 收敛两步没走完）⇒ **退回 B 补定稿**，
MUST NOT 按「身份不匹配」去问人复用与否。

### C.2 强制阅读清单（schema 依赖图优先，缺口回退超集）

每步读 `dependencies` 对象列表，按
[`references/execution-protocol-details.md`](references/execution-protocol-details.md)
的判据表核对本产物 MUST 先全文读哪些既有产物。图已覆盖按图读；图不足则回退写死超集：
`specs` 读 `proposal.md`+`design.md`，`tasks` 读 `proposal.md`+`design.md`+`specs/**`，不得跳过。

### C.3 逐产物生成协议（串行，一次一个）

1. **自取载荷**（MUST NOT 转述）：
   `openspec instructions <artifact> --change "<name>" --json`
2. **最小 schema 断言**：必需字段 `artifactId`(str) · `instruction`(str) · `template`(str) ·
   `resolvedOutputPath`(str) · `dependencies`(list)。`dependencies` MUST 是对象列表，每项含
   `id` / `done` / `path` / `description`；`context` / 当前 artifact 的 `rules` 若存在，
   MUST 分别为字符串 / 列表；生成方 MUST 把二者作为生成约束应用，MUST NOT 复制进产物
   （workflow 引用经 `~/.g/hack/resolve-workflow.sh --root <repo>` 解析后全文读）。
   任一必需字段缺失或字段类型不符 ⇒ **fail-closed 中止**，报**实际 CLI 版本** + 修复命令，
   **MUST NOT 重试同一调用**。
3. **先处理载荷语义，再写入**：
   - 成对的 `<!-- g:delegation:start -->` / `<!-- g:delegation:end -->` 区块须在**应用载荷前**整段剥离，MUST NOT 解析 Markdown；均无是 no-op，缺失/乱序/不成对则 fail-closed 报 problem+cause+fix。
   - `resolvedOutputPath` 为 glob 时只是模式，按 instruction 推导具体 `specs/<capability>/spec.md`；既有产物取 `status --json` 的 `artifactPaths.<id>.existingOutputPaths`。
   - 生成前读 status；`status` 为 `skipped` 时跳过，MUST NOT 创建任何对应文件，并从依赖阅读清单移除该 artifact。
4. **路径净化**（`resolvedOutputPath` 来自第三方 CLI，直接当写入目标 = confused deputy）：
   canonicalize 后 MUST 满足 —— ① 严格位于 `openspec/changes/<name>/` 内 ② 落在 artifact
   allowlist（`proposal.md`/`design.md`/`tasks.md`/`specs/**/*.md`）③ 仓根到目标**逐组件都不是
   symlink**（含 change 目录及祖先，拒 symlink 逃逸）。任一不满足 ⇒ 拒写并 fail-closed 报告。
5. **写入**：同目录 `.tmp-*` 临时文件 → rename **原子替换**。MUST NOT 就地半截覆盖。
6. **写后核验（C.4）**。

由主 session 亲写。

### C.4 写后核验：**存在态与合格态分开判**

每份写完先用 `openspec status --change "<name>" --json` 核对输出和下一项依赖，再对照模板与载荷核对必填章节、内容完整性与未截断。已有文件也要核验，缺项只修复对应产物。不要自行实现 Markdown 解析器。

只有全部必需产物已完成（或合法 skipped）后，才运行整项 `openspec validate "<name>" --strict --type change`。未生成 specs 时不以缺少未来 delta 为由重写 proposal 或 design。只有确认无行为变更才可显式 `skip_specs: true`。整项严格验证失败时按诊断修复并重验，禁止提交。

🔴 **诚实边界**：CLI 1.5.0 的 `validate --strict` 覆盖有已知限制，见
[`references/execution-protocol-details.md`](references/execution-protocol-details.md)。

---

## 终审（主 session，判断层兜底）

四件套生成完毕 ⇒ 以**整个 change 目录**为追溯边界，读回四份 + 纪要，核三样：

1. **纪要 ↔ 产物一致性** —— 决策遗漏、约束翻转、范围漂移。
2. **design ↔ specs 互相一致** —— 二者在 CLI 依赖图中互不依赖，矛盾无其它环节兜。
   发现冲突 ⇒ 修正并注明；**MUST NOT 因「各自与纪要一致」而放过**。
3. **config/TG 物证 + 未截断** —— 按载荷 `context/rules` 核条件槽；非平凡 design 至少一张
   组件/依赖图，TG-18 tasks 含测试覆盖图；未截断由人判。

**追溯判据**：追溯边界是整个 change 目录；只在 `decision-memo.md` 中保留被砍候选与理由也合法；
候选与理由在边界内不可追溯才算偏差，措辞压缩放过。

`design.md` 的 `## Decisions` 写明生效选择、关键理由、验收影响和切片建议（或缺席理由）。备选与讨论历史以链接指向 `decision-memo.md`，避免全文双写。两者冲突先解决再提交。

终审后按 `status` + `validate --strict` **复核全部产物完成且合格**，再打 checkpoint：

```bash
~/.g/hack/checkpoint-commit.sh g-spec-generate "相位 C 生成四件套 + 终审" -- <本次生成或修订的逐文件路径>
```

---

## 降级与诊断

失败或降级 MUST 如实进入完成报告，且包含 **problem + cause + fix**；openspec CLI 不可用或
`instructions --json` schema 不兼容时 fail-closed 中止。错误分类、退避与失败模式表见
[`references/degradation-ladder.md`](references/degradation-ladder.md)。

---

## checkpoint 纪律

- **每次 checkpoint 前先 `git status --porcelain`**，核验工作树**只含本相位预期产物**；
  含预期外条目 ⇒ **halt 报告**，不提交。
- 相位节点各打一次：`g-spec-grill`（B 收敛）、`g-spec-generate`（C 终审后）。拷问进行中 MUST NOT 提交。

---

## 出口序列（**原样贴给人，MUST NOT 转述或省略**）

终审通过后，完成报告末尾原样输出：

```
1. /clear
2. 可选：切换模型（由用户选择）
3. /g-review spec
```

阶段交界清理上下文用于检查盘面材料是否自足，并减少生成时已有结论的影响；不是独立审查的保证。模型切换由用户选择，不再要求模型档位或依赖子代理提供独立性。

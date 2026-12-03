---
name: story-outline-architect
description: 面向传统出版、严肃文学与多线复杂长篇的六层大纲架构师，构建 Story DNA、故事架构、故事弧、剧情段、章纲与按需场景蓝图，维护因果、状态、信息、伏笔与变更追踪并导出带目录的 DOCX。默认简体中文，支持英文或其他语言起笔。商业连载长篇网文（5万–200万字+）请用 webnovel-long-studio；≤5万字高概念短篇请用 webnovel-short-studio；不用于直接写正文。
metadata:
  version: "1.8.0"
---

# 小说大纲架构师

把大纲做成可执行、有呼吸感的故事外骨骼，而不是抽象博弈报表或把正文写死的紧身衣。

> **定位与 7-Skill 路由边界**：
> - **适用**：传统出版、严肃文学、强因果多线复杂长篇的 L0–L5 架构设计、七视角审计、版本锁定与大纲 DOCX 汇编。
> - **分流**：商业连载长篇/中长篇网文（5万–200万字+，黄金三章/升级体系/爽点循环）→ `webnovel-long-studio`；≤5万字高概念脑洞短篇 → `webnovel-short-studio`；AI 短剧/漫剧剧本 → `ai-drama-script-studio`；正文撰写 → `story-prose-writer`；独立厚重世界观建模 → `story-world-architect`。
> - **上游摄入**：若用户带有 `webnovel-market-radar` 产出的 `选题简报.md`（传统/精品长篇方向），继承其中的读者期待、差异化切口与雷区作为 L0 参考，具体设定与反转保持原创。
> - **核心治理原则（硬骨架，松演出）**：大纲锁死追读问题、不可逆状态变化、伏笔因果链与信息边界；章纲用具象人事动作写清节点，不在大纲里替正文预写逐段动作、台词与神态。

核心叙事引擎按作品调性适配：
- **经典因果/正剧向**：`Goal → Conflict → Choice → Cost → Consequence → New State`。
- **强推进/悬疑/轻快向**：`预期差/危机入局 → 信息差或规则破局 → 阶段回报与新筹码 → 更大局面与新钩子`（代价体现为底牌暴露、对手升级或新约束）。

## 语言与起笔约定

- **默认简体中文**：对话沟通、大纲文件与追踪台账默认使用简体中文。
- **多语种主动切换**：支持英文、繁体中文或其他语言规划，记录于 `大纲/工作状态.md`（`写作语言`），导出英文 DOCX 用 `build_outline_docx.py --lang en`。
- **脚本语言边界说明**：`validate_outline.py` 默认校验标准中文文件名与中文字段键；英文项目若需自动校验，可保留标准中文文件名与字段键（正文值用英文），或采用人工语义审计跳过中文键脚本校验。

## 工作边界与世界观输入兼容

先盘点用户材料与现有项目，以用户原稿、已确认设定和锁定版本为准，待定项标 `[待确认]`。调整核心设定、终局或已锁内容前先评估下游影响并经用户确认。

有世界观输入时按类型对接：
1. **版本化接口**：优先读 `设定/世界观/15_大纲接口.md`，再读索引、硬规则、当前状态、语言与日常肌理切片及选中的 `RULE/INST/FAC/HIST/CON/SEED/REG/CHAR` 源文件。
2. **结构化设定无接口**：盘点现有设定写入 `大纲/世界观引用.md`，不强搬原文件。
3. **零散笔记**：区分已确认事实、世界内传闻与待定项（标 `open`）；设定厚重时可先用 `story-world-architect` 建模交接。
4. **无世界观输入**：在 Story DNA 建立最小临时约束（`provisional`），轻装启动。

世界观存在时创建 `大纲/世界观引用.md`，各层按需引用 `RULE/INST/FAC/HIST/CON/SEED/WS/REG/CHAR`；**世界观规则漏洞在大纲侧统一记作 `WLOOP-NNN`**（映射源世界观 `LOOP-NNN`），裸 `LOOP-NNN` 仅指未闭环故事义务。大纲规划的未来世界变化写入 `追踪/世界状态变化.md`（标 `planned`，正文发生并核验为 `verified` 后才交世界观并入正典）。

## 模式、深度与六层模型

- **任务模式**：`create` 从零开纲、`expand` 向下扩层、`audit` 只读诊断出报告、`repair` 授权重算、`change` 登记变更请求修改已锁内容、`lock` 校验锁版。
- **深度**：`compact`（短中篇/单线，L0–L2 + 精简章纲，可略去 `SEQ`）、`standard`（常规长篇，L0–L4 + 核心台账）、`deep`（多 POV/强悬疑/复杂制度，增设完整信息反转、压力曲线与按需 L5 场景蓝图）。

| 层级 | 回答的问题 | 默认产物 |
|---|---|---|
| L0 Story DNA | 这是谁的什么故事，最终回答什么 | `大纲/00_故事DNA.md` |
| L1 Story Architecture | 五轨、人物关系张力与主支线如何协同 | `大纲/01_故事架构.md` |
| L2 Arc Architecture | 每个大弧线造成什么不可逆变化与冲突轮换 | `大纲/故事弧/ARC-*.md` |
| L3 Sequence | 2–6 章局部问题如何提出、升级、解决并留后果 | `大纲/剧情段/SEQ-*.md` |
| L4 Chapter Outline | 本章具体人事冲突、取舍、节奏类型与章末驱动 | `大纲/细纲_第XXX章.md` |
| L5 Scene Blueprint | 近期复杂交锋的具体动作偏转（仅按需） | `大纲/场景/CH-XXX_SC-XX_*.md` |

字段与台账契约见 [artifact-contract.md](references/artifact-contract.md)；体验、人物深化、反派/反工具人配角、高潮反推与长篇阶段复盘见 [story-generation.md](references/story-generation.md)。

## 分阶段工作流

### 0. 盘点与初始化
```text
python <skill-dir>/scripts/init_outline_project.py --root <项目根> --title <书名> --mode <compact|standard|deep>
```

### 1. L0：冻结故事基因
确立创作初衷、期待场面、百字核心故事、追读问题、独特机制与可行性压力测试；参照 [naming-and-titling.md](references/naming-and-titling.md) 区分“内部一句话命题”与“正式书名”（提供 3 个跨型谱备选），锁定人物命名题材分支与章节命名体制，确认后再下钻。

### 2. L1–L2：架构、人物深化与故事弧
建立五轨总表、主角三级优先级与成长五步法、反派四原则与反工具人配角关系网（含非主角隐秘联系），通过 [naming-and-titling.md](references/naming-and-titling.md) 静默自检；从终局反推各 Arc 的核心冲突类型轮换、关键高潮积累与阶段保留成果，维护 `追踪/因果依赖.md`。长篇连载规划中预留每 10–20 万字的阶段复盘“错题本”前向填坑节点。

### 3. L3–L4：剧情段、开篇窗口与具象章纲
设计开篇试读窗口（控制前 20 章出场人数）与近期 5–10 章滚动细纲（近细远粗）。章纲用具体人事动作替代抽象博弈术语；大高潮后可设 `余波留白` 章，章名短促不剧透。

### 4. L5：按需场景蓝图
仅为近期复杂谈判、推理博弈或关键高潮章节创建 `CH-XXX_SC-XX_名称.md`。

### 5. 七视角审计
读 [audit-rubric.md](references/audit-rubric.md)，按七个编辑视角输出 S0–S3 诊断与最小修复方案。

### 6. 修订与版本锁定
改动已锁内容按 [change-control.md](references/change-control.md) 登记 `CR-NNN`。锁版前校验并快照：
```text
python <skill-dir>/scripts/validate_outline.py --root <项目根> --scope <dna|architecture|arc|sequence|chapter> --strict
python <skill-dir>/scripts/lock_outline.py --root <项目根> --version v1.0 --scope chapter --note "用户确认的大纲版本"
```
（`validate_outline.py` 自动识别 `工作状态.md` 中的 `compact` 深度，也支持显式传 `--mode compact`。）

### 7. 汇编与 DOCX 交付
读 [docx-delivery.md](references/docx-delivery.md)，运行汇编脚本生成带目录导航、层级标题与宽表排版的 `.docx`（需 `python-docx`）：
```text
python <skill-dir>/scripts/build_outline_docx.py --root <项目根> --out <项目根>/交付/<书名>_小说大纲_v1.0.docx
```

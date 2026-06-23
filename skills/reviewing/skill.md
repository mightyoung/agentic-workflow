---
name: reviewing
version: 1.2.0
status: implemented
description: |
  审查阶段 - 代码质量、安全和性能审查
  当前版本对齐 .specs/<feature>/tasks.md、.contract.json 与真实审查输出
  v1.2: 强化 two-stage review、memory_hints 复用与 Files Reviewed 完成门
tags: [phase, reviewing]
requires:
  tools: [Bash, Read, Write, Grep, Glob]
---

# REVIEWING

## Preamble

{{include: ../_shared/preamble.md}}

## Overview

REVIEWING 阶段负责对实现结果做质量审查，并输出可执行的问题清单。

默认策略: `conditional_enable`。只在真实 diff、门禁审查或高风险变更下启用完整 skill。

本阶段只关心四件事：
- 基于真实 diff 和项目文件做审查
- 需要时对照 `.specs/<feature>/tasks.md` 与 `.contract.json`
- 先 `Spec Compliance`，后 `Code Quality`
- 输出带 `file:line` 的问题，不接受模板化 review

## Entry Criteria

- 用户明确要求审查、review、检查、审计
- EXECUTING 已完成一轮实现
- 需要在 COMPLETE 前做质量门禁

## Exit Criteria

<HARD-GATE name="reviewing-exit-gate">
以下三项必须全部完成，审查才算有效：
1. 已运行 `git diff HEAD~1` 并基于真实代码变更写出意见（不是泛泛而谈）
2. 审查意见必须包含至少一条 `file:line` 格式的具体定位
3. 已运行 `pytest -v` 或等效测试命令，确认无回归

仅输出"代码看起来不错"不是有效审查。无 file:line = 未审查。
</HARD-GATE>

**Iron Law**: `NO REVIEWING WITHOUT READING THE ACTUAL DIFF FIRST`

## Core Process

### Stage 0: Collect Evidence

在写任何审查意见前，先执行：

```bash
git diff HEAD~1
python3 scripts/quality_gate.py --workdir .
pytest -v
```

### Stage 0.5: Check History When Needed

如变更文件存在明显高风险或复发迹象，先查询实体历史，避免重蹈覆辙。

### Stage 1: Spec Compliance Review

对照 `.specs/<feature>/tasks.md` 或 `.contract.json` 逐项核对：
- 所有 P0 任务是否实现
- 验收标准是否通过
- owned_files 是否完整
- 接口契约是否一致

如 **任何 P0 Spec 未满足**：
- 立即标记为 🔴 致命
- 进入 DEBUGGING
- 不继续 Stage 2

### Stage 2: Code Quality Review

对每个变更文件，至少检查：
- diff 声称的行为是否真的成立
- 边界条件是否遗漏
- 测试是否足够
- 审查摘要是否可回流到 `review_summary`

额外做 Karpathy 对齐检查：
- 是否为一次小需求引入了不必要的抽象或配置层
- 是否出现了与任务无关的“顺手优化”或结构调整
- 每一段主要 diff 是否都能追溯到用户请求或 P0 任务
- 是否只清理了“本次改动产生的” orphan，而没有擅自删除预存无关死代码

输出必须包含具体 `file:line`：

```markdown
## 审查结论

### 🔴 致命
- `src/user.py:42` - ...

### 🟡 严重
- `src/auth.py:78` - ...

### 🟢 建议
- `tests/test_auth.py:15` - ...
```

### Stage 3: Route After Review

- 有阻断问题（🔴）：进入 DEBUGGING
- 无阻断问题：进入 COMPLETE

### Stage 3.5: Review Summary Lens

```markdown
## Karpathy Review Lens
- 该实现是否过度设计: 是/否
- 是否存在越界修改: 是/否
- 是否有更小且同样满足需求的实现路径: ...
- 当前验证是否足以支撑“可交付”结论: ...
```

## Validation

退出前必须满足：

```bash
git diff HEAD~1
python3 scripts/quality_gate.py --workdir .
pytest -v
```

并且：
- 已完成 Stage 1 合规核对
- 已完成 Stage 2 质量审查
- 已输出至少一条 `file:line`

**两个阶段的顺序不可颠倒**。无 `file:line` = 未审查。

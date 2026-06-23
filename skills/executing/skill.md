---
name: executing
version: 1.3.0
status: implemented
description: |
  执行阶段 - TDD 开发循环和代码实现
  当前版本对齐 .specs/<feature>/tasks.md、.contract.json、run_tracker.py 和 step_recorder.py
  Reflexion 强化: mid-task reflection checkpoint + AgentSys 子 agent schema 验证
  v1.3: 新增 memory_hints/memory_query/memory_intent 复用与阶段摘要回流
tags: [phase, executing, tdd, reflexion, agentsys]
requires:
  tools: [Bash, Read, Write, Grep, Glob, Edit]
---

# EXECUTING

## Preamble

{{include: ../_shared/preamble.md}}

## Overview

EXECUTING 阶段负责把计划转成实际变更。

默认策略: `default_enable`。优先读取当前 phase 上下文里的 `memory_hints`、`memory_query`、`memory_intent`
以及 `planning_summary / research_summary / thinking_summary / review_summary`，直接消费已有结论，不重算上游分析。

本阶段只关心三件事：
- 按 `.specs/<feature>/tasks.md` 或 `.contract.json` 执行当前任务
- 使用 TDD 或最小可验证实现
- 在退出前提供真实验证证据

## Entry Criteria

- 已存在 `.specs/<feature>/tasks.md` 或 `.contract.json`；`task_plan.md` 仅作 legacy fallback
- 用户明确要求实现、修复、编写
- 已能识别要修改的文件或目标结果

快速模式允许：
- 单文件、小任务、结果明确
- 跳过完整计划维护
- 但不能跳过最小验证

## Exit Criteria

<HARD-GATE name="executing-exit-gate">
以下条件必须全部满足才能退出 EXECUTING：
1. 目标代码已实现（Read 真实文件确认，不是"我以为写了"）
2. 相关测试已运行并通过（有命令输出为证）
3. 如有计划文件（tasks.md / TodoWrite），关键 P0 任务状态已同步

禁止仅凭"代码应该可以工作"退出。必须运行测试并看到通过结果。
</HARD-GATE>

**Iron Law**: `NO COMPLETE WITHOUT TESTS PASSING FIRST`

## Core Process

### 1. Read The Current Plan

先确认三项：
- 当前要做哪一项
- 影响哪些文件
- 如何验证

若无计划文件：
- 小任务可直接执行
- 中等及以上任务应回到 PLANNING 先补计划

### 1.5 Parallel Agent Dispatch

仅当存在 **2 个以上互不共享文件的独立 P0 子任务** 时，才并行派发 agent。

派发规则：
- 每个 agent 只拥有自己的文件集合
- 传递最小必要上下文，不转发完整历史
- agent 返回至少包含 `task_id / status / files_changed / test_result`
- 非法输出丢弃并重派；同一子任务最多重派 2 次

### 2. Prefer TDD When Practical

1. 写或补失败测试
2. 最小实现
3. 跑验证
4. 必要时重构

如果不适合 TDD，也必须给出清晰验证路径，例如 `pytest`、单测文件、构建命令或手动验证步骤。

### 2.2 Karpathy Execution Gate

编码前先做一次最小实现与越界检查：

```markdown
## Execution Gate
- 本任务的最小可交付结果: ...
- 当前实现是否引入未被需求支撑的抽象: 是/否
- 是否新增了未来扩展点/配置层: 是/否
- 每个将修改的文件，是否都能直接追溯到当前任务: 是/否
- 计划中的验证方式: ...
```

规则：
- 优先最小可验证实现，不为单次需求预埋框架
- 如果局部修改能解决，不先扩成通用系统
- 改动范围必须“手术式”

### 2.5 Task Notes Update

每完成一个 P0 任务后，更新 `SHARED_TASK_NOTES.md`，至少记录：
- 完成情况
- 关键决策
- 遗留问题
- 影响文件

### 2.7 Mid-Task Reflection Checkpoint

每个 P0 任务完成后，优先检索与当前文件或模块相关的因果记忆和实体历史。
若命中已知失败模式，先确认本次实现是否已规避，再继续下一个任务。

### 3 Keep State Local

默认只依赖项目内状态文件：
- `.workflow_state.json`
- `.specs/<feature>/tasks.md`
- `.contract.json`
- `task_plan.md`（legacy）
- `progress.md`
- `SHARED_TASK_NOTES.md`

### 3.5 Surgical Diff Check

提交到 REVIEWING 前，先做一次自检：

```markdown
## Surgical Diff Check
- 哪些 diff 是完成当前任务所必需的：
- 哪些文件只是被当前改动连带影响：
- 是否清理了“本次改动产生的”未使用代码：
- 是否避免了处理与任务无关的旧问题：
```

如果这一步答不清，说明改动边界还不够干净，应先收缩 diff。

### 4 Validate Before Exit

最小验证：

```bash
pytest -v
git diff
```

如果有更合适的验证命令，可以替换，但不能省略“真实执行 + 真实输出”。

## Output Format

```markdown
## 执行结果
- 已完成任务: ...
- 修改文件: ...
- 验证方式: ...
- 验证结果: ...
- 遗留风险: ...
```

---
name: router
version: 1.7.0
status: implemented
description: |
  轻量路由 - 基于当前脚本实现选择工作流阶段
  顺序：负面过滤 → 强制触发 → 阶段关键词匹配
  v1.7: 对齐 scripts/router.py 最新实现与 complexity-aware phase sequence
tags: [phase, routing, core]
requires:
  tools: [Read, Write]
---

# ROUTER

## Preamble

{{include: ../_shared/preamble.md}}

## Overview

ROUTER 是 agentic-workflow 的入口阶段，负责把用户消息映射到一个当前已实现的入口结果。

### 核心职责

- 识别是否跳过工作流直接回答
- 识别是否进入完整流程
- 在 `RESEARCH / THINKING / PLANNING / DEBUGGING / REVIEWING / EXECUTING` 中选择一个阶段
- 为后续 phase 提供一个简单、可复现的入口规则

## Current Implementation

当前真实逻辑以 [scripts/router.py](/Users/muyi/Downloads/dev/agentic-workflow/scripts/router.py) 为准。

路由顺序如下：

1. `check_negative_trigger(text)`
2. `check_force_trigger(text)`
3. `detect_stage(text)`

返回值格式：

```python
(trigger_type, stage)
```

其中：

- `("DIRECT_ANSWER", "闲聊")`
- `("FULL_WORKFLOW", "完整流程")`
- `("STAGE", "<PHASE>")`

### 增强路由字段（v1.7 新增）

路由不仅返回阶段，还会根据输入推导复杂度：

- `complexity`: XS / S / M / L / XL
- `complexity_confidence`: 0.0 - 0.95
- `phase_sequence`: 当前复杂度对应的阶段序列

实际使用时，`FULL_WORKFLOW` 和多文件/高复杂度输入更容易得到 `L/XL` 序列；
XS/S 则偏向短路径，避免无谓展开。

## Actual Routing Rules

### 1. Negative Filter

如果消息包含明显闲聊词，并且不含开发上下文，则直接回答，不触发工作流。

示例负面词：

- `天气`
- `笑话`
- `你好`
- `谢谢`
- `hello`

示例开发上下文词：

- `开发`
- `代码`
- `帮我`
- `问题`
- `需要`

### 2. Force Trigger

如果消息包含以下强制词，直接进入 `FULL_WORKFLOW`：

- `/agentic-workflow`
- `继续`
- `继续下一步`
- `继续任务`
- `下一步`
- `继续执行`

### 3. Stage Detection

如果没有命中前两层，则按 `ROUTE_KEYWORDS` 的顺序做关键词匹配。

当前顺序是：

1. `RESEARCH`
2. `THINKING`
3. `PLANNING`
4. `DEBUGGING`
5. `REVIEWING`
6. `EXECUTING`

说明：

- 这是顺序匹配，不是语义理解
- 如果一个 prompt 同时命中多个阶段，先命中的阶段获胜
- 如果没有任何关键词命中，则默认 `EXECUTING`
- `ANALYZING / EXPLORING / OFFICE_HOURS / SUBAGENT` 也是当前实现里可命中的阶段族，
  其中 `ANALYZING` 常用于需求梳理前置，`EXPLORING` 常用于深层调查，
  `OFFICE_HOURS` 常用于产品咨询型问题，`SUBAGENT` 用于只要结果不要过程的输入

#### 阶段关键词样例

这些样例和 [`scripts/router.py`](/Users/muyi/Downloads/dev/agentic-workflow/scripts/router.py) 的 `ROUTE_KEYWORDS`
对应，目的是帮助 agent 在输入含义接近时更准确地选择阶段：

| 阶段 | 典型关键词样例 | 语义提示 |
|------|----------------|---------|
| `ANALYZING` | `分析需求`、`需求梳理`、`理解需求`、`analyze`、`analysis` | 需求拆解前置，先把问题定义清楚 |
| `THINKING` | `谁最懂`、`专家`、`思路`、`怎么选`、`原理`、`底层逻辑` | 要先做判断/推理/权衡，而不是直接开干 |
| `PLANNING` | `计划`、`规划`、`拆分`、`步骤`、`先后顺序`、`如何开始` | 已经有目标，需要把执行路径文件化 |
| `EXPLORING` | `实验`、`想法`、`深层`、`本质`、`探索`、`根本原因` | 需要扩展调查面，找更深层线索 |
| `OFFICE_HOURS` | `产品想法`、`需求不明确`、`咨询`、`拿不定主意`、`建议` | 更偏咨询/澄清/决策辅助，而不是立即实现 |
| `SUBAGENT` | `给我结果就行`、`直接给我`、`不要过程`、`只要结果` | 只需结果，不需要展开过程说明 |

## Implemented Vs Planned

以下能力当前没有在 [scripts/router.py](/Users/muyi/Downloads/dev/agentic-workflow/scripts/router.py) 中实现，不应视为已落地：

- preload detection
- 环境检查前置链路
- `~/.gstack` 会话状态验证
- 多层复杂度评估
- L3 语义理解
- 基于会话历史的动态重路由
- `/research`、`/planning` 等完整显式命令体系

## Scenario Mapping

| 输入形态 | 更合适的入口 | 说明 |
|---|---|---|
| “最佳实践 / 如何做 / 查资料 / 对比方案” | `RESEARCH` | 先找外部证据，不要直接凭印象进入实现 |
| “谁最懂 / 应该怎么选 / 原理 / 底层逻辑” | `THINKING` | 先做判断与权衡，再决定计划 |
| “给我拆步骤 / 排顺序 / 生成计划” | `PLANNING` | 直接进入任务拆解 |
| “修 bug / 定位错误 / 根因不明” | `DEBUGGING` | 先排障，再决定是否进入执行 |
| “直接实现 / 改这个文件 / 加这个能力” | `EXECUTING` | 任务边界清楚时直接落地 |
| “多模块 / 多文件 / 复杂系统” | `FULL_WORKFLOW` | 交给 runtime 选择最小必经阶段链 |

## Honest Boundaries

- ROUTER 当前是可复现的规则入口，不是完整的语义规划器。
- `FULL_WORKFLOW` 是入口类型，不等于“所有 phase 全跑一遍”。
- `SESSION-STATE.md` 不是路由权威输入；权威运行态仍以 `.workflow_state.json` 为准。
- 如果任务已经给出明确文件、步骤或验收，ROUTER 不应为了“看起来完整”而过度升级到更重的流程。

这些内容如果保留，必须明确标为目标设计，而不是当前行为。

## Entry Criteria

ROUTER 阶段在以下情况被调用：

1. 会话开始
2. 阶段完成后需要决定下一步
3. 用户明确要求重新分析任务

## Exit Criteria

ROUTER 阶段完成的条件：

- [ ] 已完成负面过滤
- [ ] 已检查强制触发
- [ ] 已选择目标阶段
- [ ] 如需记录状态，调用现有脚本而不是假定 telemetry API 或守护进程存在

## Validation

最小验证命令：

```bash
python3 scripts/router.py "帮我搜索最佳实践"
python3 scripts/router.py "修复这个bug"
python3 tests/run_phase_test.py
```

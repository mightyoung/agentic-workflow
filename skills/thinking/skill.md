---
name: thinking
version: 1.4.0
status: implemented
description: |
  专家推理阶段 - 模拟专家视角分析问题
  谁最懂？TA会怎么说？添加安全专家、性能专家视角
  第一性原理：识别基本事实，从零构建，质疑假设
  ToT 强化：量化评分 + 自动回溯检测
  v1.4: 新增 thinking_methods 和 thinking_mode 字段
tags: [phase, thinking, expert-reasoning, first-principles, tree-of-thoughts]
requires:
  tools: [Bash, Read, Write, Grep, Glob]
---

# THINKING

## Preamble

{{include: ../_shared/preamble.md}}

## Overview

THINKING 阶段负责形成可交接的分析结论，而不是直接开始规划或编码。

核心方法：
- 问“谁最懂，这个人会怎么判断”
- 先调查事实，再找主要矛盾
- 用第一性原理和最小可行方案校验复杂方案
- 用 `thinking_mode` 和 `thinking_methods` 表达当前方法选择

三类常见工作流：
- 新项目启动 → `investigation_first`
- 复杂问题攻坚 → `contradiction_analysis`
- 方案迭代优化 → `mass_line_iteration`

## Entry Criteria

- 用户要求深度分析、专家判断、方案对比
- 需要判断底层逻辑、顶层设计或关键取舍
- 涉及安全、性能或多方案竞争

## Exit Criteria

<HARD-GATE name="thinking-exit-gate">
THINKING 阶段结束前必须满足：
1. 选择了 2-3 个与任务直接相关的专家角色
2. 每个专家视角给出具体结论
3. 输出标准 THINKING Result（Status + Confidence + 推荐行动）
4. 给出调查结论、主要矛盾、阶段判断和局部攻坚点
</HARD-GATE>

**Iron Law**: `NO PLANNING WITHOUT THINKING CONCLUSIONS FIRST`

## Core Process

### Step 0: Assumption Register

先显式登记假设和最小方案：

```markdown
## Assumption Register
- 已确认事实: ...
- 隐含假设: ...
- 未决歧义: ...

## Simplicity Baseline
- 最小可行方案: ...
- 为什么它可能已经足够: ...
```

### Step 1: Lightweight ToT

当存在多条可行路径时，先做 2-3 个候选方向的轻量比较：
- 每个方向写出核心思路、风险、可行性
- 给出量化分数
- 分差很小就保留多个方向进入下一步

### Step 2: First-Principles Analysis

围绕三件事展开：
1. 基本事实是什么
2. 哪些是假设
3. 从零构建会怎样

### Step 3: Investigation and Contradiction

至少输出：
- 调查结论
- 主要矛盾
- 阶段判断
- 局部攻坚点

### Step 4: Handoff to Planning

THINKING 的目标是形成可交接结果，而不是扩写成大而全的文档。
进入 PLANNING 前，确保 `thinking_summary` 和 `thinking_handoff_contract` 已可消费。

## Output Format

```markdown
## THINKING Result
- Status: ...
- Confidence: ...
- 专家视角: ...
- 调查结论: ...
- 主要矛盾: ...
- 阶段判断: ...
- 局部攻坚点: ...
- 推荐行动: ...
```

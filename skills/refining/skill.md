---
name: refining
version: 1.0.0
status: implemented
description: |
  迭代精炼阶段 - 固化"发现问题→分析问题→修改错误"的反馈循环
  用于检测、诊断和修复工作流中的问题和错误
tags: [phase, feedback, iteration]
requires:
  tools: [Read, Write, Grep, Glob, Bash, Agent]
---

# REFINING

## Preamble

{{include: ../_shared/preamble.md}}

## Overview

REFINING 阶段负责把“发现问题 → 分析问题 → 修改错误 → 验证结果”跑成闭环。

本阶段不是重新发明流程，而是把其他阶段暴露出来的问题做成一次明确的反馈循环。

## Entry Criteria

- 用户明确要求迭代、改进、优化、精炼
- 其他阶段发现无法就地解决的问题
- 审查或测试发现严重问题

## Core Loop

### Step 1: DISCOVER

识别问题来源：
- 审查意见
- 测试失败
- 用户反馈
- 一致性 / 完整性 / 可行性 / 性能 / 对齐问题

按严重程度分级：
- `P0_CRITICAL`
- `P1_HIGH`
- `P2_MEDIUM`
- `P3_LOW`

### Step 2: ANALYZE

至少说明：
- 问题描述
- 根本原因
- 影响范围
- 修复约束
- 可选方案与推荐方案

### Step 3: FIX

执行修复并记录：
- 修复了哪些问题
- 修改了哪些文件
- 还剩哪些问题待后续处理

### Step 4: VERIFY

确认：
- 修复是否真实生效
- 是否引入回归
- 是否需要继续下一轮精炼

## Output Format

```markdown
## REFINING Result
- DISCOVER: ...
- ANALYZE: ...
- FIX: ...
- VERIFY: ...
- 下一步: ...
```

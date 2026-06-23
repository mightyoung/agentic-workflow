---
name: office-hours
version: 1.0.0
status: implemented
description: |
  产品咨询阶段 - 在开始编码前重构产品想法
  问正确的问题，确保理解用户真正想要什么
tags: [phase, product, consultation]
requires:
  tools: [Read, Write, AskUserQuestion]
---

# OFFICE HOURS

## Preamble

{{include: ../_shared/preamble.md}}

## Overview

OFFICE HOURS 是产品咨询阶段，负责在开始编码前澄清产品想法。

核心职责：
- 识别用户真正要解决的问题
- 区分需求、假设和伪需求
- 输出结构化的澄清结果，供 PLANNING / THINKING 使用

## Entry Criteria

- 用户描述了产品想法或功能需求，但目标仍不清晰
- 用户表达了痛点而非明确方案
- 任务方向不确定，需要先做产品层澄清

## Exit Criteria

- 产品需求已澄清，核心目标得到确认
- 目标用户和场景已明确
- 成功指标或验收标准已初步定义
- 关键风险和约束已识别

## Core Process

### Step 1: Identify Product Intent

先回答四个问题：
1. 用户真正想解决什么问题
2. 问题本质是什么
3. 用户现在如何解决
4. 成功标准是什么

### Step 2: Detect Fake Requirements

重点识别这些模式：
- 过早优化
- 猜测需求
- 功能蔓延
- 技术驱动
- 完美主义
- 竞争焦虑

### Step 3: Ask the Right Questions

围绕五类问题追问：
- 目标用户
- 使用场景
- 成功指标
- 约束与风险
- MVP 范围

### Step 3.5: Deep Dive

必要时追加：
- 假设追问
- 反面追问
- 极限追问
- 5-Why
- 创造性质问

### Step 4: Write Clarification Output

至少输出：
- 原始需求
- 真正的问题
- 目标用户
- 核心场景
- 成功标准
- 关键风险
- 建议下一步

## Output Format

```markdown
# 产品需求澄清
- 原始需求: ...
- 真正的问题: ...
- 目标用户: ...
- 核心场景: ...
- 成功标准: ...
- 风险与约束: ...
- 建议下一步: ...
```

---
name: research
version: 1.1.0
status: implemented
description: |
  研究调研阶段 - 搜索最佳实践和技术方案
  将研究结果存入 `.research/findings/findings_{session}.md`
  v1.1: 新增 research_summary 字段和 evidence_status 追踪
tags: [phase, research]
requires:
  tools: [Bash, Read, Write, Grep, Glob, WebSearch, WebFetch]
---

# RESEARCH

## Preamble

{{include: ../_shared/preamble.md}}

## Overview

RESEARCH 阶段负责获取外部事实和权威参考，并把结果结构化写入 `.research/findings/findings_{session}.md`。

默认策略: `defer_or_lighten`。只有在需要外部事实、最佳实践或来源对比时才进入本阶段。

本阶段只关心三件事：
- 明确研究问题
- 用真实搜索拿到可引用来源
- 输出可被 THINKING / PLANNING 消费的 findings

## Entry Criteria

- 用户明确要求搜索、调研、选型、最佳实践
- 需要外部资料支撑技术决策
- 需要来源、案例、官方文档或社区经验

## Exit Criteria

<HARD-GATE name="research-exit-gate">
以下条件必须全部满足：
1. `.research/findings/findings_{session}.md` 已存在且内容 > 100 字
2. 至少使用过一次真实搜索工具（WebSearch/WebFetch）
3. 搜索工具不可用时，必须明确告知用户，不得静默降级
</HARD-GATE>

**Iron Law**: `NO THINKING WITHOUT FINDINGS FIRST`

## Auto-Verify

```bash
find .research/findings -type f -name 'findings_*.md' -size +100c | grep -q .
```

## Core Process

### Step 1: Define the Research Question

先写清楚：
- 用户原始请求
- 核心研究问题
- 搜索范围

并登记最小假设：

```markdown
## 假设清单
- 已确认事实: ...
- 待验证假设: ...
- 可能存在的多种解释: ...
```

### Step 2: Use Real Search

搜索优先级：
1. `WebSearch`
2. `WebFetch`
3. 工具全部不可用时，明确告知用户并停止伪装成“研究完成”

### Step 3: Judge Source Quality

至少区分：
- 官方文档 / 标准
- 官方 repo / 成熟项目
- 技术博客 / 社区讨论

规则：
- 低可靠来源要交叉验证
- 无法证实的结论必须标记为“待确认”
- 冲突来源必须显式写出冲突点

### Step 4: Write Findings

输出到 `.research/findings/findings_{session}.md`，至少包含：
- 研究问题
- 方法
- 关键发现
- 来源
- 结论
- 建议

## Output Format

```markdown
# 研究发现 - [主题]

## 研究问题
...

## 关键发现
- ...

## 来源
- ...

## 结论
...
```

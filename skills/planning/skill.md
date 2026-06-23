---
name: planning
version: 1.3.0
status: implemented
description: |
  规划阶段 - 任务拆分和计划制定
  正式规划链: .specs/<feature>/spec.md → plan.md → tasks.md → .contract.json
  task_plan.md 已降级为兼容投影层，供旧 runtime/frontier 读取
  v1.3: 新增 planning_mode 字段标识规划模式
tags: [phase, planning]
requires:
  tools: [Bash, Read, Write, Grep, Glob]
---

# PLANNING

## Preamble

{{include: ../_shared/preamble.md}}

## Overview

PLANNING 阶段负责把任务拆成可以执行和验证的步骤。

默认策略: `defer`。本阶段默认不注入重型 skill，上游分析结论优先通过 `thinking_summary`、`research_summary`
和 `memory_hints` 进入规划链。

正式规划链：
1. `.specs/<feature>/spec.md`
2. `.specs/<feature>/plan.md`
3. `.specs/<feature>/tasks.md`
4. `.contract.json`

`task_plan.md` 仅作 legacy 投影，不再是主输出。

## Entry Criteria

- 用户要求计划、规划、拆分
- 任务明显涉及多个文件或步骤
- 执行前需要先定义范围、验收和顺序

## Exit Criteria

<HARD-GATE name="planning-exit-gate">
根据复杂度，以下条件必须全部满足才能退出 PLANNING：

**XS/S**: TodoWrite 已列出任务项
**M**: `.specs/<feature>/tasks.md` + `.contract.json` 已生成
**L/XL**: 完整 spec-kit 已创建，且每个关键任务有验收方式和 owned_files
</HARD-GATE>

**Iron Law**: `NO EXECUTING WITHOUT A PLAN FIRST`

## Auto-Verify

```bash
test -d .specs && find .specs -mindepth 1 -type f | grep -q . || test -f task_plan.md
```

## Core Process

### Step 1: Clarify Scope

- 提炼一句话目标
- 识别硬约束
- 明确不做什么

### Step 2: Break Work Down

优先拆成 `P0 / P1 / P2`：
- `P0`: 不完成就无法交付
- `P1`: 重要但不阻塞主路径
- `P2`: 优化项

每个任务至少包含：
- `status`
- `description`
- `acceptance`
- `owned_files`
- `verification`

### Step 3: Create Spec Artifacts

使用 runtime 或手动创建 `.specs/<feature>/spec.md / plan.md / tasks.md`。

### Step 4: Create Contract

基于 plan 和 tasks 生成 `.contract.json`，用于履约门禁。

### Step 5: Output Contract Visualization

在进入 EXECUTING 前，向用户输出可读摘要：

```markdown
## 任务契约
- 目标: ...
- P0: ...
- P1: ...
- 明确不做: ...
```

## Validation

```bash
bash scripts/check_template.sh .
python3 -m task_decomposer --from-spec --feature-id myfeature
python3 -c "from contract_manager import create_phase_contract; create_phase_contract('任务名', '描述', '.')"
```

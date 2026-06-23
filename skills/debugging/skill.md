---
name: debugging
version: 1.2.0
status: implemented
description: |
  调试阶段 - 系统化问题定位和修复
  5步调试法：闻味道 → 揪头发 → 照镜子 → 执行 → 复盘
  包含压力升级机制和7项检查清单
  v1.2: 强化 context-aware 激活、memory_hints 复用与失败升级事件记录
tags: [phase, debugging, problem-solving]
requires:
  tools: [Bash, Read, Write, Grep, Glob, Edit]
---

# DEBUGGING

## Preamble

{{include: ../_shared/preamble.md}}

## Overview

DEBUGGING 阶段负责系统化定位问题并修复。

默认采用 5 步法：闻味道 → 揪头发 → 照镜子 → 执行 → 复盘。

运行时约束：
- 局部简单修复默认降到 `0% / 25%`
- 复杂或重复失败才升到 `50%`
- `syntax_error`、`type_error`、`quality_gate_failed`、重复 `test_failure` 才触发升级

## Entry Criteria

- 收到明确的 bug 报告或问题描述
- 遇到执行失败、错误异常或不符合预期的情况
- 从其他阶段转来的需要调试的问题

<HARD-GATE name="no-fix-before-root-cause">
禁止在未完成 Phase 1（根因调查）前提出任何修复方案。
"我觉得可能是..." 不是根因。"代码第 42 行的条件判断在 X 场景下失效" 才是根因。
</HARD-GATE>

**Iron Law**: `NO FIXES WITHOUT ROOT CAUSE INVESTIGATION FIRST`

## Exit Criteria

<HARD-GATE name="debug-exit-gate">
以下三项必须全部满足，缺一不可：
1. 根本原因已用具体 file:line 证据确认（不是猜测）
2. 修复后相关测试全部通过（必须运行并看到输出）
3. 复盘总结已记录（至少包含：根因 + 修复方案 + 预防措施）
</HARD-GATE>

## Core Process

### Step 0.5: Reflexion 检索

开始调试前先检索历史反思：

```bash
python3 scripts/memory_longterm.py \
  --op search-causal \
  --query "${错误信号，如: ModuleNotFoundError / TypeError unsupported |}" \
  --limit 3 2>/dev/null || true

python3 scripts/memory_longterm.py \
  --op search \
  --query "${问题关键词，如: import error / type annotation / contract gate}" \
  --intent debug \
  --limit 3 2>/dev/null || true
```

处理规则：
- `search-causal` 命中：优先参考已验证修复方案
- `search` 命中：在 Step 1/2 中优先考虑历史教训
- 无结果：正常继续

### Step 1: 闻味道

进入 DEBUGGING 时，先执行以下命令收集信息：

```bash
git diff HEAD~3 --stat
git log --oneline -5
python3 -m pytest --tb=long -q 2>&1 | tail -50
python3 -m ruff check . 2>&1 | head -20 || true
```

然后完成：
1. 收集错误信息
2. 复现问题
3. 确定问题域
4. 评估影响范围

升级规则：
- 1 次失败：继续 Step 2
- 2 次失败：切换调试策略
- 3 次失败：进入深度分析模式

### Step 2: 揪头发

使用根因分析：
1. 5Why
2. 鱼骨图
3. 差异分析
4. 假设验证

当原因不明确时，使用竞争假设法（ACH）：
1. 理解假设
2. 定义证据标准
3. 收集直接证据
4. 收集支持证据
5. 测试假设
6. 评估置信度
7. 报告发现

升级规则：
- 2 次失败：切换方案
- 3 次搜索+读源码
- 4 次完整检查
- 5 次以上：最小 PoC

### Step 3: 照镜子

审查自身改动：
1. 检查最近修改
2. 审查相关代码
3. 验证假设
4. 对比文档

至少过一遍 7 项检查：
- 日志
- 边界
- 并发
- 资源
- 配置
- 依赖
- 环境

### Step 4.5: Simple-Failure Downgrade

对于明显的局部小修复，优先轻量调试：
- 单文件、低依赖、错误信息明确 → `0% / 25%`
- 多文件联动、失败重复、根因不清 → `50%`

### Step 4: 执行

1. 制定修复方案（最小修改原则）
2. 实施修复
3. 编写或更新测试
4. 执行验证
5. 交叉验证

规则：
- 修复必须包含测试覆盖
- 不能只修表面，要解决根因
- 避免引入新的技术债务

### Step 5: 复盘

1. 记录问题根因和修复方案
2. 提取可复用模式
3. 识别预防措施
4. 更新检查清单

必要时写入语言反思：

```bash
python3 scripts/memory_longterm.py \
  --op add-experience \
  --exp "Task:[问题类型] Trigger:[触发场景] Mistake:[错误行为] Fix:[正确做法] Signal:[识别特征]" \
  --confidence 0.7 \
  --scope project
```

## Output Format

```markdown
症状: ...
根因: file:line ...
修复: ...
验证: ...
复盘: ...
```

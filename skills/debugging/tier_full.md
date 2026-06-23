<!-- tier:50% -->

## DEBUGGING — Deep Triage

## Step 0.5 — Reflexion Search

调试开始前先查历史修复路径：

```bash
python3 scripts/memory_longterm.py --op search-causal --query "${error_signal}" --limit 3 2>/dev/null || true
python3 scripts/memory_longterm.py --op search --query "${problem_keywords}" --intent debug --limit 3 2>/dev/null || true
```

命中因果链时，优先复用已验证 Fix，避免重复试错。

## Step 1 — Collect Real Evidence

```bash
git diff HEAD~3 --stat
git log --oneline -5
python3 -m pytest --tb=long -q 2>&1 | tail -50
python3 -m ruff check . 2>&1 | head -20 || true
```

必须提炼出：症状、复现条件、问题域、影响范围。

## Step 2 — Root Cause Before Fix

使用 5Why + ACH 竞争假设法：
- 至少生成多个候选根因
- 为每个假设写出确认/否定证据
- 用最小复现或代码证据仲裁，而不是凭感觉修

## Step 3 — Full Check When Needed

复杂问题再展开 7 项检查：
- 日志
- 边界
- 并发
- 资源
- 配置
- 依赖
- 环境

## Step 4 — Minimal Fix And Regression

- 只修改已确认的根因链路
- 补测试或更新测试
- 运行相关验证，并检查交叉回归

## Step 5 — Review And Reflection

- 输出根因、修复、验证、预防措施
- 非极简单问题应写入结构化 Reflexion 经验
- 3 次以上假设失败时切换策略，不继续惯性试错

<!-- tier:70% -->

# EXECUTING — Full

## Working Contract

- 复用 `planning_summary` / `research_summary` / `thinking_summary` / `review_summary`
- 先看 `memory_hints`、`memory_query`、`memory_intent`，避免重犯已知问题
- 默认使用项目内状态文件，不假设外部守护进程或隐藏 telemetry

## Full Flow

### Step 1 — Read Before Writing

- 任务来自 `.specs/<feature>/tasks.md` 或 `.contract.json`
- 小任务可直接做；中等及以上复杂度缺计划时，退回 PLANNING

### Step 2 — Minimal Build Loop

1. 先补失败测试或定义清晰验证命令
2. 只实现当前任务所需最小改动
3. 跑验证并修正到通过
4. 仅在验证通过后做局部重构

### Step 3 — Karpathy Execution Gate

编码前确认：
- 最小可交付结果是什么
- 是否引入未被需求支撑的抽象、配置层、扩展点
- 每个将修改的文件是否都能直接映射到当前任务
- 本轮验证命令是什么

### Step 4 — Parallel Dispatch Guard

仅当存在多个互不冲突的 P0 子任务时才并行。每个子 agent 必须：
- 只修改被分配文件
- 返回 `task_id / status / files_changed / test_result / concerns`
- schema 不合法时丢弃并重派；最多重派 2 次

### Step 5 — Reflection And Diff Check

- 每个 P0 完成后，查询历史失败模式；命中则先确认本次已规避
- 进入 REVIEWING 前做一次 `Surgical Diff Check`
- 只清理本次改动产生的 orphan，不顺手处理无关旧问题

## Validation

```bash
test -f .contract.json || test -f task_plan.md
python3 scripts/run_tracker.py --op=stats
```

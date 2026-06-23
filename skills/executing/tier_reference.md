<!-- tier:100% -->

# EXECUTING — Reference

## Use This Layer Only When

- 需要并行派发子任务
- 需要补 `SHARED_TASK_NOTES.md` 模板
- 需要处理中断续接或子 agent 输出异常

## Parallel Dispatch Template

```text
- Agent 1: 实现 <模块A>，只改 <文件列表A>
- Agent 2: 实现 <模块B>，只改 <文件列表B>
- 返回: task_id / status / files_changed / test_result / concerns
```

规则：
- 只传最小必要上下文
- 不跨文件边界
- schema 非法则重派；最多 2 次

## Reflection Queries

```bash
python3 scripts/memory_longterm.py --op search-causal --query "<当前任务涉及文件或模块>"
python3 scripts/memory_longterm.py --op search-entity --query "<主要修改文件名>"
```

## TASK_NOTES Template

```markdown
## T001 任务名 — YYYY-MM-DD
- 完成情况: DONE / DONE_WITH_CONCERNS
- 关键决策: ...
- 遗留问题: ...
- 影响文件: ...
```

## Edge Cases

- 无计划文件但任务很小：允许快速模式，但仍保留最小验证
- 中断恢复：复用 `progress.md` / checkpoint / `context_for_next_phase`
- 任务全部完成：进入 REVIEWING 或 COMPLETE，不在 EXECUTING 内自宣结束

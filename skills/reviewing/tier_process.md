<!-- tier:45% -->

# REVIEWING - Process

## Entry Criteria

- 用户要求审查，或 EXECUTING 完成后需要交付门禁
- 审查对象是实际变更，不是猜测中的代码

## Stage 0 — Collect Evidence First

写意见前先执行：

```bash
git diff HEAD~1
python3 scripts/quality_gate.py --workdir .
pytest -v
```

主要变更文件可额外查询历史问题记录，用于加权审查重点。

## Stage 1 — Spec Compliance

对照 `.specs/<feature>/tasks.md` 或 `.contract.json` 检查：
- P0 任务是否真正实现
- 验收标准是否通过
- owned files / 接口契约是否一致

任一 P0 未满足：立即标记阻断并停止后续质量审查。

## Stage 2 — Code Quality

仅在 Stage 1 无阻断时执行，逐文件检查：
- 功能是否与 diff 声称一致
- 边界条件、错误处理、测试覆盖是否充分
- 是否引入安全风险、过度设计、越界修改
- 每段主要 diff 是否都能追溯到任务

## Required Output

- 审查意见必须包含 `file:line`
- 结果按 `🔴 / 🟡 / 🟢` 分级
- 有阻断问题进入 DEBUGGING；否则可进入 COMPLETE

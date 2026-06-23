<!-- tier:65% -->

# REVIEWING - Full

## Full Review Contract

- `Spec Compliance` 必须先于 `Code Quality`
- `git diff`、质量门、测试结果是主证据，不接受泛泛评价
- 审查目标是发现阻断问题、回归风险、缺失测试和越界改动

## Stage Details

### Stage 0 — Evidence

```bash
git diff HEAD~1
python3 scripts/quality_gate.py --workdir .
pytest -v
python3 scripts/memory_longterm.py --op search-entity --query "changed_file" --limit 3 2>/dev/null || true
```

### Stage 1 — Spec Compliance

最少回答四个问题：
- 所有 P0 任务是否实现
- 验收标准是否通过
- owned files 是否完整
- 接口契约是否与计划一致

若发现未完成的 P0 或契约偏移，直接输出阻断意见并结束本阶段。

### Stage 2 — Code Quality

逐文件检查以下维度：
- 功能正确性与边界条件
- 错误处理与测试覆盖
- 安全风险
- 过度设计、顺手修改、任务外 diff

## Required Review Output

```markdown
## 审查结论

### 🔴 致命
- `path/to/file.py:42` - ...

### 🟡 严重
- `path/to/file.py:78` - ...

### 🟢 建议
- `tests/test_x.py:15` - ...
```

## Karpathy Lens

结论里必须额外回答：
- 是否过度设计
- 是否存在越界修改
- 是否有更小但同样满足需求的实现路径
- 当前验证是否足以支撑“可交付”

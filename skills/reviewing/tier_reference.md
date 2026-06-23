<!-- tier:100% -->

# REVIEWING - Reference

## Use This Layer Only When

- 需要一个完整审查示例来校准输出格式
- 需要提醒自己哪些反模式必须避免
- 需要 spec-kit / legacy 审查差异的备忘

## Minimal Review Example

```markdown
## 审查结论

### 🔴 致命
- `src/auth.py:12` - broad exception catch masks real failures

### 🟡 严重
- `src/auth.py:8` - missing token expiry check

### 🟢 建议
- `tests/test_auth.py:15` - add error-path coverage
```

## Review Anti-Patterns

- 只说“代码看起来不错”，没有 `file:line`
- 不看 `git diff` 就开始审
- Stage 2 先于 Stage 1
- 不查历史问题，重复放过已知失败模式

## Spec Modes

- 完整 spec-kit：对照 `.specs/<feature>/tasks.md` 和 `.contract.json`
- legacy 模式：对照 `task_plan.md`，但仍需 `file:line`

## History Query

```bash
python3 scripts/memory_longterm.py --op search-entity --query "changed_file" --limit 3
```

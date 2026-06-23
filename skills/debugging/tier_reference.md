<!-- tier:100% -->

# DEBUGGING — Reference

## Use This Layer Only When

- 需要输出完整调试结论模板
- 需要回顾失败模式分类或证据强度
- 需要处理难复现、依赖、环境类边缘故障

## Completion Status

- `DONE`: 根因确认，修复完成，测试通过
- `DONE_WITH_CONCERNS`: 已修复但仍有边缘风险
- `BLOCKED`: 缺工具、权限或关键证据
- `NEEDS_CONTEXT`: 需要用户补充上下文

## Report Template

```markdown
## DEBUGGING Completion Report
- 问题摘要: ...
- 根因: ...
- 修复方案: ...
- 验证结果: ...
- 最终状态: DONE / DONE_WITH_CONCERNS / BLOCKED / NEEDS_CONTEXT
```

## Failure Modes

- Logic / Data / State / Integration / Resource / Environment

## Evidence Ladder

- Direct: 直接 file:line 或可复现测试证据
- Correlational: 变更后错误率上升、日志关联
- Testimonial: 口头或经验性描述
- Absence: 应有检查或分支缺失

## Hard Cases

- 无法复现：补环境信息、日志、最小复现条件
- 第三方依赖：先查已知变更，再评估升降级或 workaround
- 环境差异：比对 env、lockfile、权限、时区、容器差异

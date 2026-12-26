# 最小项目记忆

入口由 `project-profile.yaml` 的 `development.design_index` 指向。索引使用 UTF-8 JSON，文档路径相对仓库根。`game` 是顶层设计，其他主题按需添加（如 `combat`、`world`）。每个主题必须恰有一个 `active`，可以保留多个 `archived`，路径不能重复。旧项目可以直接索引已有文档，不必改目录或复制内容。

设计换代时把同主题旧条目标记为 `archived`，同时添加新的 `active`，在新文档写明取代范围、保留的约束、迁移和回归。未被明确替代的行为应保留。下面仅为示例：

```json
{"documents": [
  {"topic":"game", "status":"active", "path":"docs/game/vision.md"},
  {"topic":"world", "status":"archived", "path":"docs/history/grid.md"},
  {"topic":"world", "status":"active", "path":"docs/world.md"}
]}
```

运行 `python3 .agents/skills/godot-framework-router/scripts/check_design.py`。检查器只验证路径和唯一性，不推断文档内容是否正确。`active` 中的待定项仍然是待定项。新项目先确定一次要验证的玩家行为；不要为了填表虚构答案。

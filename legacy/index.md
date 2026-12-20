---
order: 0
---

# 历史归档（Legacy）

本区保存已停止维护、被替代或仅用于迁移参考的文档。**内容可能过时，不再保证与当前代码一致**；新部署请从[快速开始](/getting-started/)与[服务与项目](/services/)开始。

## HSNPhira 旧后端（v1 / v2）

- HSNPhira v1：[后端](/legacy/hsnphira-v1/backend) · [前端](/legacy/hsnphira-v1/frontend)（Python/Flask 微服务）。
- HSNPhira v2 旧版：[后端](/legacy/hsnphira-v2/backend) · [前端](/legacy/hsnphira-v2/frontend) · [HSNBot](/legacy/hsnphira-v2/bot) · [Web Monitor](/legacy/hsnphira-v2/web-monitor) · [logprocessor](/legacy/hsnphira-v2/phira-mp-logprocessor)。

## Phira-mp 相关旧实现

- [phira-mp](/legacy/hsnphira-v2/phira-mp/rust)：上游 Rust 基础实现。
- [cpp-phira-mp](/legacy/hsnphira-v2/phira-mp/cpp)：C++ 重写实验。
- [Lua/Cpp Phira-mp](/legacy/hsnphira-v2/phira-mp/lua-cpp)：已停止维护。
- `gooophira-mp`（社区 Go 实现）与 `pdfp-pmp-plugin`（实验性，当前不可用）未在站内镜像，请直接看各自仓库 README。

## 迁移指南

- [HSNPhira v2 数据迁移](/legacy/migration/hsnphira-v2-data)：SQLite → PostgreSQL 的数据迁移步骤（历史方案，先读风险提示）。
- [HSNPhira v2 后端 → HSN 插件](/legacy/migration/hsnphira-v2-backend-to-plugin)：旧 Python 后端与新 WASM 插件的架构/API/鉴权差异。

> 迁移前请备份数据库与配置，并在测试环境验证；PMP 当前版本要求 PostgreSQL，不再提供 JSON 回退。若迁移文档与[部署 PMP](/deploy/pmp)冲突，以部署文档为准。

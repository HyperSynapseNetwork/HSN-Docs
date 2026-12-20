---
order: 0
---

# 参考手册

参考页由 `scripts/docs_sync.py` 从各产品仓库固定 Release/tag 同步生成，顶部标注来源、提交与许可。**不要直接编辑生成页**：先改上游 `docs/`，再运行同步脚本。手写的入口页（本页、[服务与项目](/services/)、[部署与使用](/deploy/)）不受同步覆盖。

## Phira-mp+（PMP，`v2.2.1`）

| 文档 | 内容 |
|---|---|
| [功能总览](/reference/pmp/features) | PMP 相对 phira-mp 的新增能力、持久化、插件与管理功能 |
| [对外 API](/reference/pmp/api) | HTTP/SSE/WS、OpenUDS、Capability 映射表与 WIT 插件 API |
| [CLI 手册](/reference/pmp/cli) | `pmpd` 启动参数、`pmp` 客户端命令、OpenUDS 命令目录与基准测试 |
| [插件开发](/reference/pmp/plugin-dev) | WIT ABI（16 接口 / 72 宿主函数）、manifest v2、示例与测试 |
| [配置 JSON Schema](/synced/pmp/config-schema.json) | `server_config.yml` 的机器可读 Schema（由 PMP 仓库提供） |
| [版本轴](/reference/pmp/versioning) | server / plugin_sdk / server_api / wit_abi / wire_protocol / db_schema |
| [架构](/reference/pmp/architecture) · [测试](/reference/pmp/testing) · [错误码 (EN)](/reference/pmp/error-codes.en) | 开发与排障参考 |

## Phira+ 三件套（预览）

| 组件 | 文档 |
|---|---|
| 契约 | [冻结契约与错误契约说明](/reference/phira-plus/contracts) · [OpenAPI](/synced/ppb/openapi.json) · [实时通道](/synced/ppb/realtime.json) · [路由面](/synced/ppb/route-surface.json) |
| Backend（PPB） | [API 导航](/reference/phira-plus/backend/api) · [配置](/reference/phira-plus/backend/configuration) · [PMP 集成](/reference/phira-plus/backend/pmp-integration) · [开发](/reference/phira-plus/backend/development) · [Golden Deployment](/reference/phira-plus/backend/golden-deployment) |
| Frontend（PPF） | [快速开始](/reference/phira-plus/frontend/getting-started) · [配置](/reference/phira-plus/frontend/configuration) · [开发](/reference/phira-plus/frontend/development) |
| Panel | [配置](/reference/phira-plus/panel/configuration) · [开发](/reference/phira-plus/panel/development) |

## 其他

- HSN 插件当前只有仓库 README 级文档（已同步为[插件部署](/deploy/hsnphira-v2-plugin)）；端点/SSE 事件映射表后续应作为独立参考页从插件仓库生成。
- 历史项目（HSNPhira v1/v2、phira-mp、cpp-phira-mp、web-monitor、logprocessor 等）见 [legacy](/legacy/)。
- 配置 Schema、OpenAPI 等机器可读文件在构建后位于 `/synced/...`；同步锁文件 `docs-sync.lock.json` 记录每个生成页的来源提交与哈希。

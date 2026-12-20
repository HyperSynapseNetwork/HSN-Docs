---
order: 0
---

# 服务与项目

HSN 围绕 Phira 多人游戏提供一组服务端、前端与配套工具。本页是唯一的人工维护“服务地图”：先看定位与状态，再进入对应文档。状态含义：

- **Active**：当前维护，文档与 Release 跟随。
- **Preview**：早期开发/预览，接口和部署方式可能变化，不建议直接用于生产。
- **Legacy**：历史项目或已停止维护，归档在 [legacy](/legacy/)，仅作参考。

## 当前主线

| 项目 | 定位 | 状态 | 仓库 | 文档 |
|---|---|---|---|---|
| **Phira-mp+（PMP）** | Phira 多人游戏服务端：游戏协议、房间运行时、WASM 插件、PostgreSQL 持久化与 HTTP/SSE/WS 管理接口 | Active · `v2.2.1` | [Phira-mp-plus](https://github.com/HyperSynapseNetwork/Phira-mp-plus) | [概览](/services/pmp) · [部署](/deploy/pmp) · [参考](/reference/pmp/api) |
| **HSNPhira v2 前端 + HSN 插件** | 面向玩家/管理的 HSNPhira v2 Web 前端；Web API 与房间 SSE 由 `hsnphira-v2-pmp-plugin` 以 WASM 插件形式运行在 PMP 内 | Active · 插件 `v0.2.68` | [HSNPhira](https://github.com/HyperSynapseNetwork/HSNPhira) · [HSNPhira-v2-PMP-plugin](https://github.com/FireflyF09/HSNPhira-v2-PMP-plugin) | [安装插件](/deploy/hsnphira-v2-plugin) · [快速开始](/getting-started/) |
| **HSN Docs** | 本门户：快速开始、服务地图、部署指南与由产品仓库同步生成的参考手册 | Active | [HSN-Docs](https://github.com/HyperSynapseNetwork/HSN-Docs) | 本页 |

## Phira+ 三件套（预览）

Phira+ 是下一代平台：`PPB`（统一后端，身份/策略/控制/社区）、`PPF`（Nuxt 3 官网与 WASM 查看器）、`Panel`（管理控制台）。三个仓库的 README 均标注**早期开发阶段，不建议在生产环境部署**；接口以 [冻结契约](/reference/phira-plus/contracts) 与 OpenAPI 为准。

| 组件 | 定位 | 状态 | 仓库 | 文档 |
|---|---|---|---|---|
| **Phira+ Backend（PPB）** | 统一后端；通过 OpenUDS 控制 PMP，不直连 PMP PostgreSQL；拥有身份/策略/控制/偏好/通知/审计 | Preview · `v0.1.127` | [Phira-plus-Backend](https://github.com/HyperSynapseNetwork/Phira-plus-Backend) | [概览](/services/phira-plus/backend) · [部署](/deploy/phira-plus/backend) · [参考](/reference/phira-plus/backend/api) |
| **Phira+ Frontend（PPF）** | 玩家侧官网/展示层；所有数据来自 PPB；含 WASM 谱面/房间查看器与 Tauri 2 壳 | Preview · `v0.1.0` | [Phira-plus-frontend](https://github.com/HyperSynapseNetwork/Phira-plus-frontend) | [概览](/services/phira-plus/frontend) · [参考](/reference/phira-plus/frontend/getting-started) |
| **Phira+ Panel** | 全站 noindex 的管理控制台，权限驱动的运维 UI | Preview · `v0.1.0` | [Phira-plus-panel](https://github.com/HyperSynapseNetwork/Phira-plus-panel) | [概览](/services/phira-plus/panel) · [部署](/deploy/phira-plus/panel) |

## 配套服务与社区工具

| 项目 | 定位 | 状态 | 仓库 | 文档 |
|---|---|---|---|---|
| **HSN-Push** | HSNPM 通知服务：监听房间 SSE，经 Web-Push 向订阅者推送新房间通知 | Preview（AGPL-3.0） | [HSN-Push](https://github.com/HyperSynapseNetwork/HSN-Push) | [概览](/services/hsn-push) |
| **HSNBot** | 基于 NoneBot2 / OneBot V11 的 QQ 群机器人插件集合（房间查询、监控、统计） | 社区工具，按需维护 | [HSNBot](https://github.com/HyperSynapseNetwork/HSNBot) | 仓库 README |
| **HSNMC** | HyperSynapseNetwork Minecraft 互通服务器信息 | 社区服务 | — | [MC 互通服务器](/community/hsnmc) |

## 历史与归档

以下项目已停止维护、被替代或仅保留兼容价值，文档归档在 [legacy](/legacy/)，不进入主导航：

- **HSNPhira v1 / v2 旧后端**（Python/Flask + SQLite）已被 PMP 与 HSN 插件替代。
- **phira-mp**（上游基础）、**cpp-phira-mp**、**Lua/Cpp Phira-mp**（已停止维护）、**gooophira-mp**（社区 Go 实现）、**pdfp-pmp-plugin**（实验性，README 明确当前不可用）。
- **phira-web-monitor**、**phira-mp-logprocessor**：旧监控/日志链路；Web 查看能力已由 PPF 的 WASM 查看器继承。
- **HSNPhira v2 数据迁移**与旧后端迁移指南：见 [legacy/migration](/legacy/migration/hsnphira-v2-data)。

> 维护提示：新增/下线项目时先改本页与 [docs-sync.json](https://github.com/HyperSynapseNetwork/HSN-Docs/blob/main/docs-sync.json)，再同步对应文档；不要直接手改生成的参考页。

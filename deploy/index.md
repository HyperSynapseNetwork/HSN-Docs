---
order: 0
---

# 部署与使用

本页按“我要部署什么”组织入口。大多数用户只需要 **PMP + HSN 插件**；Phira+ 三件套仍处于预览阶段。

## 部署矩阵

| 目标 | 推荐路径 | 文档 | 备注 |
|---|---|---|---|
| Phira-mp+（PMP） | Linux 一键安装（默认自动准备本机 PostgreSQL）；也可用外部数据库、Docker、Windows 安装器或内嵌 PostgreSQL | [部署 PMP](/deploy/pmp) | 当前稳定版 `v2.2.1` |
| HSNPhira v2 插件 | 下载 Release `.wasm` + `capabilities.json` 放入 `plugins/`，重启 `pmpd` | [插件部署](/deploy/hsnphira-v2-plugin) | 当前 Release `v0.2.68`；下一版将改为内嵌 `pmp-manifest` |
| Phira+ Backend（PPB） | 一键安装 / Docker Compose / Native systemd | [快速开始](/deploy/phira-plus/backend) · [部署运维](/deploy/phira-plus/backend-ops) | 预览；需能访问 PMP OpenUDS socket |
| Phira+ Frontend（PPF） | SSG 构建产物静态托管；Tauri 壳另见文档 | [部署 PPF](/deploy/phira-plus/frontend) | 预览 |
| Phira+ Panel | SPA 构建产物 + 反代，必须输出 `X-Robots-Tag: noindex` | [快速开始](/deploy/phira-plus/panel) · [部署运维](/deploy/phira-plus/panel-ops) | 预览 |
| HSN-Push | 见仓库 README（Rust 服务 + Web-Push VAPID 配置） | [概览](/services/hsn-push) | 预览 |

## 升级与迁移

- **PMP 升级/回滚**：使用 `install.sh` 的 `upgrade` / `rollback`，或按 [部署 PMP](/deploy/pmp) 的二进制/Docker 升级步骤；涉及旧版本遗留 WAL/DLQ 时先读部署文档的升级章节。
- **旧 HSNPhira v2 后端 → HSN 插件**：迁移说明归档在 [legacy/migration](/legacy/migration/hsnphira-v2-data)，请先读完风险与现状再操作。
- **旧配置项/旧二进制**：PMP 2.0 起二进制改名为 `pmpd` / `pmp` / `pmp-admin`，默认路径与服务名改为 `pmpd`；旧文档中的 `phira-mp-plus-server*` 二进制与旧 systemd 服务名已不适用，请以本页链接的当前部署文档为准。

## 版本与来源

本页不复制版本细节；生成页顶部会标明来源仓库、固定 tag、提交与许可。稳定版参考页固定到最新 Release tag，预览项目固定到其最新 Release；`main` 分支上尚未发布的内容不会出现在稳定版参考中。

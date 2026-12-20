---
order: 0
---

# 快速开始

本页只给最短可用路径：安装 Phira-mp+（PMP）→ 验证服务 → 安装 HSNPhira v2 插件 → 按需进入 Phira+。当前稳定版：PMP `v2.2.1`、HSN 插件 `v0.2.68`；版本以[服务与项目](/services/)与各仓库 Release 为准。

## 前置条件

- 一台 Linux x86_64 / aarch64 服务器（或 Windows x86_64）；PMP 不支持 macOS 服务端。
- 一个可用的 Phira 账号；生产部署还需要域名与反向代理。
- PMP 需要 PostgreSQL。`install.sh` 默认会安装并准备本机 PostgreSQL；也可以传入已有数据库。

## 1. 安装 PMP

```sh
curl -fsSL https://github.com/HyperSynapseNetwork/Phira-mp-plus/releases/latest/download/install.sh -o install.sh
sudo sh install.sh
```

脚本会下载并校验 Release 资产（默认安装到 `~/.local/bin`），自动安装缺失的 `curl`、`ca-certificates` 与 PostgreSQL，创建 `pmp` 角色和 `phira_mp_plus` 数据库，并把随机密码写入 `/etc/pmpd/database_url`（`0600`）。

外部数据库或用户级安装：

```sh
sh install.sh --user --db-url 'postgres://user:password@host:5432/phira_mp_plus'
```

完整选项（Docker、Windows、内嵌 PostgreSQL、升级/回滚/卸载）见[部署与使用](/deploy/pmp)。

## 2. 验证 PMP

```sh
systemctl status pmpd                       # 标准安装的 systemd 服务名
curl -fsS http://127.0.0.1:12347/health/live
curl -fsS http://127.0.0.1:12347/health/ready
pmp status                                  # 通过 OpenUDS 查询 daemon 状态（可选）
```

`http_port` 默认 `12347`，是内部 HTTP/SSE/WebSocket 端口，不应直接暴露到公网；对外请通过反向代理。

## 3. 安装 HSNPhira v2 插件

HSN 插件为 HSNPhira v2 前端提供访客统计、房间列表/详情、游玩时长排行与房间 SSE 事件流。当前 Release `v0.2.68` 的资产是 `.wasm` + `hsnphira-v2-pmp-plugin.capabilities.json`，两者必须放在同一目录、同一文件名基：

```sh
# systemd 标准安装的插件目录（也可用 server_config.yml 的 plugins_dir 指定）
sudo mkdir -p /var/lib/pmpd/plugins
sudo wget -O /var/lib/pmpd/plugins/hsnphira-v2-pmp-plugin.wasm \
  https://github.com/FireflyF09/HSNPhira-v2-PMP-plugin/releases/latest/download/hsnphira-v2-pmp-plugin.wasm
sudo wget -O /var/lib/pmpd/plugins/hsnphira-v2-pmp-plugin.capabilities.json \
  https://github.com/FireflyF09/HSNPhira-v2-PMP-plugin/releases/latest/download/hsnphira-v2-pmp-plugin.capabilities.json
sudo systemctl restart pmpd
```

验证插件与端点：

```sh
pmp exec "plugin list"
curl -fsS http://127.0.0.1:12347/api/rooms/info
```

- 插件需要 `state.read` 与 `http` 能力（`http` 为敏感能力，须显式声明）。
- 下一版插件会把 manifest v2 内嵌进 `.wasm`（`pmp-manifest` custom section）；在对应 Release 发布前，请以上面的 `v0.2.68` 资产说明为准。
- 详细说明与源码构建见[插件部署](/deploy/hsnphira-v2-plugin)。

## 4. 下一步

| 我想… | 去这里 |
|---|---|
| 配置数据库、反向代理、升级与排障 | [部署 PMP](/deploy/pmp) |
| 查 CLI / HTTP API / 配置项 / WIT 插件开发 | [参考手册](/reference/) |
| 部署 Phira+ 三件套（早期开发，预览） | [部署与使用](/deploy/) |
| 迁移旧 HSNPhira v2 后端数据 | [legacy 迁移指南](/legacy/migration/hsnphira-v2-data) |
| 了解各项目定位与维护状态 | [服务与项目](/services/) |

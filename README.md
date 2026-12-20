# HSN Docs

HyperSynapse Network 技术文档站（VitePress）。面向部署者、插件开发者与运维人员，入口为 `https://docs.phira.htadiy.com`。

## 信息架构

| 目录 | 内容 | 维护方式 |
|---|---|---|
| `index.md`、`getting-started/` | 首页与 5 分钟上手路径 | 手写 |
| `services/` | 服务地图与项目概览（PMP、HSN 插件、Phira+ 三件套、配套服务） | 手写入口 + 产品 README 同步 |
| `deploy/` | 部署、升级与迁移入口 | 手写入口 + 产品 `docs/deployment*` 同步 |
| `reference/` | CLI、API、配置、WIT、版本轴、Phira+ 契约 | **全部同步生成**，勿手改 |
| `development/` | 文档维护与贡献规则 | 手写 |
| `community/` | 群规、用户协议、隐私政策、团队、捐赠、MC 互通 | 手写 + PMP 隐私政策同步 |
| `legacy/` | 停止维护项目与旧后端迁移归档 | 归档，不进入主导航 |

## 文档源与同步

产品仓库是文档的唯一事实源；本仓库只保存手写入口页与固定 Release 的生成副本：

- 同步清单：`docs-sync.json`（源仓库、`latest-release` / `branch:` / `tag:` / `commit:`、文件映射、排序、许可）。
- 同步锁：`docs-sync.lock.json`（解析出的 tag/commit、每个生成文件的源哈希与生成哈希）。
- 生成器：`scripts/docs_sync.py`（`sync` / `verify` / `check-upstream` / `status`，仅依赖 Python 标准库 + git，原始文件缓存在 `.docs-cache/`）。
- 内容与链接门禁：`scripts/check_docs.py`（规则见 `docs-policy.json`）。
- 侧边栏：`scripts/generate-sidebar.mjs` 按目录与 frontmatter `order` 生成，不再扫描非导航目录。
- 旧 URL/归档：`redirects.json` → `postbuild` 生成静态跳转页（校验目标存在）；`npm run redirects:nginx` 生成 `deploy/nginx/redirects.conf` 301 片段；`legacy/` 自动 `noindex` 且不进 sitemap。维护者操作见 [deploy/nginx/README.md](deploy/nginx/README.md)。

常用命令（Node ≥ 20、Python ≥ 3.10）：

```bash
npm ci
python3 scripts/docs_sync.py verify      # 按 lock 固定提交重新生成并比对（CI 必跑）
npm run build                            # VitePress 构建；prebuild 生成 sidebar；postbuild 生成旧 URL 跳转页
python3 scripts/check_docs.py            # 内容/链接/陈旧声明/托管副本检查
python3 scripts/docs_sync.py sync        # 上游有新 Release 时更新生成页与 lock
python3 scripts/docs_sync.py check-upstream  # 只报告上游漂移，不写文件
```

## 本地开发

```bash
npm install
node scripts/generate-sidebar.mjs
npm run dev        # http://localhost:5173
npm run build      # .vitepress/dist/
npm run preview
```

CI（`.github/workflows/docs-ci.yml`）在 PR/push 上执行 `verify` → `build`（含跳转目标校验）→ `check_docs.py`；`.github/workflows/docs-sync.yml` 定时检查上游 Release 并开同步 PR。部署工作流（`deploy.yml`）在 rsync 前同样执行 `verify` → `build` → `check_docs.py`，然后发布 `.vitepress/dist/`；部署凭据只存在于仓库 Secrets，不写入仓库或文档。

## 部署与旧 URL

- 合并到 `main`（或手动 dispatch）会触发 `deploy.yml`：先在 GitHub Actions 中执行 `docs_sync.py verify`、`npm run build`、`check_docs.py`，再通过 rsync 发布 `.vitepress/dist/`；部署目标与凭据在仓库变量/Secrets 中，本仓库不记录。
- 旧 URL 默认由静态跳转页承接（随 rsync 生效）；如需 HTTP 301，按 [deploy/nginx/README.md](deploy/nginx/README.md) 将 `deploy/nginx/redirects.conf` include 进站点 Nginx 配置。服务器配置变更由维护者执行，不由 workflow 自动修改。
- 团队头像由仓库内 `public/images/team/<login>.png` 提供（`TeamMember.vue` 优先本地、缺失时回退 GitHub）；构建不再联网下载头像。

## 新增/修改文档

- 产品文档：先改上游 `docs/` 并通过上游门禁，再在本仓库 `docs-sync.json` 增加映射并 `sync`。
- 手写页：直接编辑，但不要复制产品参考内容；遵守 `development/index.md` 的深浅分离与去个人化规则。
- 历史项目：放进 `legacy/` 并在 `legacy/index.md` 登记替代关系。
- 非中文翻译：当前仅保留 `zh-CN`；重新启用语言前先补全快速开始/服务地图/社区入口并在 `docs-policy.json` 登记。

## 许可与归属

本站点代码与手写内容沿用仓库声明的许可（需补充 `LICENSE` 文件）；生成页保留上游许可与来源链接（PMP、Phira+ 为 Apache-2.0；HSN-Push 为 AGPL-3.0；HSN 插件仓库未声明许可，同步页标注“未声明”）。复制/再分发生成内容时请遵守对应上游许可。

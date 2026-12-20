---
order: 0
---

# 开发与文档维护

本页面向 HSN-Docs 的贡献者与维护者。产品代码的贡献指南在各自仓库（例如 PMP 的 `AGENTS.md` / `docs/development/`）；这里只说明文档站如何维护。

## 单一事实源

- **产品文档的源在各自产品仓库**：PMP 在 `docs/`，PPB/PPF/Panel 在 `docs/` + `contracts/`，HSN 插件在 `README.md` + `docs/`。
- **HSN-Docs 只保存**：手写入口/指南页（首页、快速开始、服务地图、部署入口、社区与归档）+ 由 `scripts/docs_sync.py` 生成的参考页与资产。
- **稳定渠道固定 Release tag**：`docs-sync.json` 中 `ref: "latest-release"` 解析最新稳定 SemVer tag；预览项目（Phira+）同样固定其最新 Release；`branch:` 只用于没有 Release 的项目。
- `docs-sync.lock.json` 记录每个生成页的源仓库、tag、commit、源文件哈希与生成文件哈希；生成页带 `sync_generated: true` frontmatter 和来源横幅。

## 日常修改流程

1. 改产品文档：先在对应产品仓库改 `docs/` 并通过该仓库的文档门禁（PMP：`python3 scripts/check-docs.py`；PPB/PPF：各自 `check-current-docs.py` / 契约门禁）。
2. 改入口/指南：直接改 HSN-Docs 的手写页（`index.md`、`getting-started/`、`services/`、`deploy/`、`reference/index.md`、`community/`、`legacy/`）。
3. 同步参考：`python3 scripts/docs_sync.py sync`（按 manifest 拉取固定 tag，重写链接/资产，更新 lock）。
4. 本地校验：`npm run build` → `python3 scripts/check_docs.py`（`prebuild` 只生成 sidebar，不再联网下载头像）。
5. 提 PR；CI 依次执行 `docs_sync.py verify` → `npm run build` → `check_docs.py`。

## 页面编写规则

- **深浅分离**：入口/指南页保持短（通常 < 100 行），给出目标、前置条件、步骤、验证和“下一步”；长参考放 `reference/`，由产品仓库同步。
- **不写个人/内部历史**：对外文档只写产品与部署事实；不写个人迁移经历、内部服务器路径、发布/审计流水号、临时工作分支。需要保留的历史放 `legacy/` 并标注“不再维护”。
- **链接**：站内用相对路径或根路径（如 `/deploy/pmp`），不要写死 `https://docs.phira.htadiy.com/...`；外部图片先镜像到 `public/synced/`。
- **版本**：不要手写“最新版本”细节；引用生成页顶部标注的固定版本，或链接 Release 页。
- **语言**：当前阶段门户只保留中文（`zh-CN`），`en` / `ja` / `zh-tw` 旧目录在迁移时移除；重新启用英文时须整体补齐快速开始、服务地图与社区入口，并在 `docs-policy.json` 的 `locale_dirs` 中登记，禁止留下过期翻译。
- **归档**：停止维护的项目移入 `legacy/`，从主导航移除，并在 [legacy](/legacy/) 索引中说明替代关系；`legacy/` 不参与过期声明与 stub 检查。

## 本仓库的文档 CI

| 检查 | 工具 | 作用 |
|---|---|---|
| 生成页完整性 | `scripts/docs_sync.py verify` | 按 lock 中固定 commit 重新生成并比对哈希，防止手改/陈旧生成页 |
| 站点构建 | `npm run build` | VitePress 构建与死链检查、页面渲染 |
| 内容/链接规则 | `scripts/check_docs.py` | 占位页、stub、旧二进制/旧服务名、许可声明、绝对域名链接、托管副本、locale/sidebar、内部链接 |
| 上游漂移 | `scripts/docs_sync.py check-upstream`（定时） | 发现新 Release/上游改动后自动开同步 PR |
| 外部链接 | `scripts/check_docs.py --external-links`（可选，warn-only） | 探测外部链接可达性，不作为门禁 |

## 新增一个产品文档

1. 在产品仓库新增/修改 `docs/*.md`，确保其内部链接可解析，并跑通本仓库门禁。
2. 在 `docs-sync.json` 对应 source 的 `files` 中增加映射（`src` → `dest`，设置 `order`）；若是资产（Schema/OpenAPI/图片），把 `dest` 放到 `public/synced/<project>/...`。
3. 在 [reference/index.md](/reference/index.md) 或对应服务/部署入口页添加入口。
4. `sync` → `build` → `check_docs.py`，提 PR。

## 旧 URL、归档与 noindex

- 迁移后的旧地址（`/guide/v3/phira-mp-plus/*.html`、`/guide/v1|v2/*`、`/guide/other-docs/*`、`/en|ja|zh-tw/*` 等）记录在 [`redirects.json`](https://github.com/HyperSynapseNetwork/HSN-Docs/blob/main/redirects.json)，由 `scripts/generate-redirects.mjs` 在 `postbuild` 生成静态跳转页（带 `noindex`/`canonical`），并对每个目标做存在性校验（目标缺失会让构建失败）。
- `npm run redirects:nginx` 会从同一份 `redirects.json` 生成 `deploy/nginx/redirects.conf`（301 规则）；当前 rsync 部署不自动改服务器 Nginx，静态跳转页先保证旧链接可用，维护者按 [`deploy/nginx/README.md`](https://github.com/HyperSynapseNetwork/HSN-Docs/blob/main/deploy/nginx/README.md) 把 snippet include 进站点 server 块即可升级为 301。
- `legacy/` 页面由 `config.mts` 的 `transformHead` 注入 `robots=noindex, nofollow`，sitemap 过滤 `/legacy/`；不进入主导航。
- 构建保持 VitePress 默认 `cleanUrls: false`（输出 `.html`），与现有 Nginx `try_files $uri $uri/ /404.html` 兼容；不要改成 `cleanUrls: true`，除非同步更新服务器配置。

## 已知限制

- `check_docs.py` 校验内部路由与相对文件链接，但不解析 Markdown 标题锚点；锚点由 VitePress 构建与人工复核覆盖。
- 静态跳转页是 `meta refresh` + JS，不是 HTTP 301；需要严格 301/SEO 时由维护者按 [`deploy/nginx/README.md`](https://github.com/HyperSynapseNetwork/HSN-Docs/blob/main/deploy/nginx/README.md) 使用 `deploy/nginx/redirects.conf`（含 include、验证与回滚步骤）。
- 同步 PR 使用 `GITHUB_TOKEN` 推送时不会再触发 `pull_request` 工作流；`docs-sync.yml` 因此在开 PR 前自行跑 `build` + `check_docs.py`，或改用 GitHub App/PAT 触发常规 CI。
- 生成页的许可跟随上游仓库；HSN-Docs 站点代码/内容自身的许可证需在 `LICENSE` 中明确（当前仓库 README 写 MIT 但没有 LICENSE 文件）。

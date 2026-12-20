# 旧 URL 跳转与 Nginx 301（维护者）

> 面向 HSN-Docs 维护者的操作说明；不包含服务器地址、SSH 用户或任何凭据。部署仍由 `.github/workflows/deploy.yml` 使用仓库 Secrets 完成，本目录只提供可选的 Nginx 片段。

## 当前行为（无需改服务器）

- [`redirects.json`](../../redirects.json) 是旧 → 新 URL 的单一清单（覆盖迁移前的 `guide/**`、`en/ja/zh-tw` 页面与旧 locale 根，共 125 条）。
- `npm run build` 的 `postbuild` 会运行 [`scripts/generate-redirects.mjs`](../../scripts/generate-redirects.mjs)，把条目生成静态跳转页到 `.vitepress/dist/`（`meta refresh` + `canonical` + `noindex`），并校验每个目标在构建产物中存在；目标缺失会直接让构建失败。
- 静态跳转页随 rsync 自动发布：旧链接**立即**可跳转（HTTP 200 + 客户端跳转），不需要改 Nginx。
- `legacy/` 页面由 `.vitepress/config.mts` 注入 `robots=noindex, nofollow`，并从 sitemap 排除；它们不进入主导航。

## 升级为 HTTP 301（可选）

[`redirects.conf`](redirects.conf) 由 `npm run redirects:nginx` 从同一份 `redirects.json` 生成，含 125 条 `location = /old { return 301 /new; }`。

在站点 `server` 块中（保留现有 `root`/`index` 与 `try_files $uri $uri/ /404.html;`）加入：

```nginx
include /etc/nginx/snippets/hsn-docs-redirects.conf;
```

由维护者在服务器上执行（本仓库不自动修改服务器配置）：

1. 将 `deploy/nginx/redirects.conf` 放到 `/etc/nginx/snippets/hsn-docs-redirects.conf`（路径可自定，与 `include` 一致）。
2. 在站点 `server` 块中加入上一行的 `include`。
3. 执行 `sudo nginx -t && sudo systemctl reload nginx`。
4. 验证（示例）：

   ```bash
   curl -sI "https://<站点域名>/guide/v3/phira-mp-plus/readme.html" | head -3
   # 期望：HTTP/2 301 与 location: /services/pmp.html
   ```

   未 include 时该 URL 返回静态跳转页（200 + `meta refresh`），也能正常跳转。
5. 回滚：删除 `include` 行后执行 `nginx -t && reload`；静态跳转页仍然保留。

## 新增/修改旧 URL

1. 编辑 [`redirects.json`](../../redirects.json)：键为旧路径，值为新路径；`/` 结尾表示目录，`.html` 表示页面，其他资产（如 `.json`）只生成 Nginx 规则、不生成静态跳转页。
2. 运行 `npm run build`：`postbuild` 会校验目标存在并生成静态跳转页。
3. 运行 `npm run redirects:nginx` 重新生成 [`deploy/nginx/redirects.conf`](redirects.conf)。
4. 提交 `redirects.json` 与 `deploy/nginx/redirects.conf`；PR 的 Docs CI 会重新执行 `verify` → `build` → `check_docs.py`。

## 注意

- 保持 `cleanUrls: false`（VitePress 默认）：链接渲染为 `*.html`，与现有 Nginx 的 `try_files $uri $uri/ /404.html;` 兼容；改成 `true` 前必须同步调整服务器配置。
- 不要把服务器地址、SSH 用户、Secrets 或内部部署流水写进本目录或任何公开文档；部署凭据只保存在 GitHub Secrets。
- 旧路径覆盖范围见 `redirects.json`；`legacy/` 归档页不跳转，直接可访问但 `noindex`。

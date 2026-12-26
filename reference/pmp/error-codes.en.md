---
title: "Error Codes & CLI Reference"
source_repo: "HyperSynapseNetwork/Phira-mp-plus"
source_ref: "v2.2.2"
source_commit: "9fde28af109dc6101e3ef41670858e08b927515a"
source_path: "docs/development/error-codes.en.md"
source_license: "Apache-2.0"
sync_generated: true
order: 80
---

::: info 自动同步页面
来源：[`HyperSynapseNetwork/Phira-mp-plus`](https://github.com/HyperSynapseNetwork/Phira-mp-plus) @ `v2.2.2` · 文件 [`docs/development/error-codes.en.md`](https://github.com/HyperSynapseNetwork/Phira-mp-plus/blob/9fde28af109dc6101e3ef41670858e08b927515a/docs/development/error-codes.en.md) · 提交 `9fde28af109d` · 许可：Apache-2.0。本页由 `scripts/docs_sync.py` 生成，请勿直接编辑；修改请先改上游文档再重新同步。
:::

# Error Codes & CLI Reference

This page lists exit codes and error output conventions. Command syntax and behaviour are documented in one place: [`docs/cli.md`](/reference/pmp/cli) (daemon console commands, `pmpd`/`pmp` options and `pmp-admin`). Installer exit codes live in [`docs/deployment.md`](/deploy/pmp).

## Exit Codes

Three different exit-code sets exist — make sure you are reading the right one.

### `pmpd` / `pmp` / `pmp-admin`

| Code | Meaning | When |
|------|---------|------|
| `0` | Success | Normal shutdown |
| `1` | Runtime error | Startup failure, PostgreSQL init failure, invalid config (including `pmpd --check-config` validation failure), incomplete persistence |
| `2` | Usage error | Invalid CLI arguments (including `--check-config` + `--init-config` together, `--embedded`/`--external` conflicts, or `--embedded`/`--external`/`--force` without `--init-config`) |
| `10` | Restart requested | Auto-update applied; the process exits after graceful shutdown and must be restarted by the operator or a self-managed supervisor |
| `130` | Forced interrupt | Second SIGINT during shutdown |
| `101` | Panic | Unrecoverable internal error |

Config entry points: `pmpd --check-config` exits `0` (valid) / `1` (invalid or missing config); `pmpd --init-config [PATH]` exits `0` (template printed/written) / `1` (write, validation or overwrite refusal failure); `--check-config` combined with `--init-config` exits `2`.

### Installers

- `install.sh`: `0` success, `2` usage, `3` unsupported environment, `4` download/checksum failure, `5` database/dependency, `6` config, `7` service, `8` health check, `9` refuses automatic rollback after an irreversible migration. See [docs/deployment.md](/deploy/pmp).
- `install.ps1`: `0` success, `1` unexpected error/self-test failure, `2` usage, `4` download/checksum, `5` database/config, `6` config write, `7` service/install, `8` health check. See [docs/deployment.md](/deploy/pmp).

## CLI Command Reference

Command syntax, arguments and examples are maintained in [`docs/cli.md`](/reference/pmp/cli) (single source); this page only covers exit codes and error formatting. Backups are handled by the standalone `pmp-admin` binary, not the server console:

```bash
pmp-admin backup create [output_dir]
pmp-admin backup verify <path>
pmp-admin backup restore --dry-run <backup_dir>
pmp-admin backup restore <backup_dir> --yes [--overwrite] [--allow-running]
```

## Error Message Format

```
  ✗ <error description>
  ◆ <info message>
  ✓ <success message>
  ○ <neutral/status message>
```

The daemon console also emits localised messages through its Fluent catalogues (`locales/`); command/`pmp` exit codes and machine-readable JSON responses are stable interfaces, while the human-readable wording may change.

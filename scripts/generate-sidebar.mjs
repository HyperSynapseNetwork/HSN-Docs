/**
 * scripts/generate-sidebar.mjs
 *
 * Builds the VitePress sidebar from the curated top-level sections below and
 * the `order` frontmatter field.  Unlike the old scanner this:
 *   - only exposes navigation sections (legacy/ is reachable from /legacy/ but
 *     not injected into the main nav/sidebar)
 *   - supports nested groups of arbitrary depth (services/phira-plus/backend)
 *   - never invents labels from raw directory names for known groups
 *   - does not rely on network access (avatars are committed under public/)
 *
 * Output: .vitepress/cache/sidebar.json
 */

import { readFileSync, writeFileSync, existsSync, readdirSync, mkdirSync } from 'node:fs'
import { resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

const __dirname = dirname(fileURLToPath(import.meta.url))
const ROOT = resolve(__dirname, '..')
const CACHE_DIR = resolve(ROOT, '.vitepress/cache')
const OUT_FILE = resolve(CACHE_DIR, 'sidebar.json')

// Top-level sections. `legacy` is generated for the /legacy/ sidebar but is
// intentionally absent from the main navigation in config.mts.
const SECTIONS = [
  { dir: 'getting-started', label: '快速开始' },
  { dir: 'services', label: '服务与项目' },
  { dir: 'deploy', label: '部署与使用' },
  { dir: 'reference', label: '参考' },
  { dir: 'development', label: '开发与文档维护' },
  { dir: 'community', label: '社区与协议' },
  { dir: 'legacy', label: '历史归档' },
]

// Display labels for nested groups. Unlisted directories fall back to a
// readable capitalisation.
const DIR_LABELS = {
  'phira-plus': 'Phira+ 三件套',
  pmp: 'Phira-mp+ (PMP)',
  backend: '后端 (PPB)',
  frontend: '前端 (PPF)',
  panel: '管理面板 (Panel)',
  migration: '迁移指南',
  'hsnphira-v1': 'HSNPhira v1',
  'hsnphira-v2': 'HSNPhira v2',
  'phira-mp': 'Phira-mp',
}

function readFrontmatter(filePath) {
  try {
    const content = readFileSync(filePath, 'utf-8')
    const match = content.match(/^---\n([\s\S]*?)\n---/)
    return match ? match[1] : ''
  } catch {
    return ''
  }
}

function extractOrder(filePath) {
  const fm = readFrontmatter(filePath)
  const m = fm.match(/^order:\s*(\d+)\s*$/m)
  return m ? parseInt(m[1], 10) : 999
}

function extractTitle(filePath) {
  try {
    const content = readFileSync(filePath, 'utf-8')
    const body = content.replace(/^---\n[\s\S]*?\n---\n?/, '')
    const h1 = body.match(/^#\s+(.+?)\s*$/m)
    if (h1) return h1[1].trim()
    const fm = readFrontmatter(filePath)
    const t = fm.match(/^title:\s*"?(.+?)"?\s*$/m)
    if (t) return t[1]
  } catch { /* fallback */ }
  return '未命名'
}

function dirLabel(name) {
  if (DIR_LABELS[name]) return DIR_LABELS[name]
  return name.replace(/[-_]/g, ' ').replace(/\b\w/g, c => c.toUpperCase())
}

function buildItems(absDir, relDir) {
  if (!existsSync(absDir)) return { order: 999, items: [] }
  const entries = readdirSync(absDir, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))
  const out = []
  let minOrder = 999

  for (const entry of entries) {
    const full = resolve(absDir, entry.name)
    if (entry.isDirectory()) {
      const child = buildItems(full, relDir ? `${relDir}/${entry.name}` : entry.name)
      if (!child.items.length) continue
      minOrder = Math.min(minOrder, child.order)
      out.push({
        order: child.order,
        text: dirLabel(entry.name),
        items: child.items,
        collapsed: false,
      })
    } else if (entry.isFile() && entry.name.endsWith('.md')) {
      const isIndex = entry.name === 'index.md'
      const stem = entry.name.replace(/\.md$/, '')
      const order = isIndex ? -1 : extractOrder(full)
      minOrder = Math.min(minOrder, order)
      const link = isIndex
        ? (relDir ? `/${relDir}/` : '/')
        : `/${relDir ? relDir + '/' : ''}${stem}`
      out.push({
        order,
        text: isIndex ? '概览' : extractTitle(full),
        link,
      })
    }
  }

  out.sort((a, b) => a.order - b.order || a.text.localeCompare(b.text, 'zh-Hans-CN'))
  return {
    order: minOrder,
    items: out.map(({ order, ...rest }) => rest),
  }
}

const sidebar = {}
for (const section of SECTIONS) {
  const abs = resolve(ROOT, section.dir)
  const { items } = buildItems(abs, section.dir)
  if (items.length) sidebar[`/${section.dir}/`] = items
}

mkdirSync(CACHE_DIR, { recursive: true })
writeFileSync(OUT_FILE, JSON.stringify(sidebar, null, 2) + '\n', 'utf-8')
const total = Object.values(sidebar).reduce((sum, items) => sum + items.length, 0)
console.log(`✅ sidebar: ${total} top-level item(s) across ${Object.keys(sidebar).length} section(s) → ${OUT_FILE}`)

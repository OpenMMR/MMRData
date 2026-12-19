// The catalogue entries (datasets/*.md) with what the check found (generated/<slug>.json), for the list page and
// the page of each entry. Entries whose name starts with "_" are templates and not listed.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import matter from 'gray-matter'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..')

export function loadEntries() {
  const dir = path.join(root, 'datasets')
  return fs.readdirSync(dir)
    .filter((f) => f.endsWith('.md') && !f.startsWith('_'))
    .map((f) => {
      const slug = f.slice(0, -3)
      const { data, content } = matter(fs.readFileSync(path.join(dir, f), 'utf-8'))
      const gen = path.join(root, 'generated', `${slug}.json`)
      const check = fs.existsSync(gen) ? JSON.parse(fs.readFileSync(gen, 'utf-8')) : null
      return { slug, ...data, check, content }
    })
    .sort((a, b) => String(b.check?.zenodo?.publication_date ?? '').localeCompare(String(a.check?.zenodo?.publication_date ?? '')))
}

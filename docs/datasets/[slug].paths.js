import { loadEntries } from '../.vitepress/entries.js'

export default {
  paths() {
    return loadEntries().map(({ content, ...e }) => ({ params: { ...e, slug: e.slug }, content }))
  },
}

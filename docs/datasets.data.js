import { loadEntries } from './.vitepress/entries.js'

export default {
  watch: ['../datasets/*.md', '../generated/*.json'],
  load() {
    return loadEntries().map(({ content, ...e }) => e)
  },
}

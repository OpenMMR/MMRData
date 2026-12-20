import { loadEntries } from './.vitepress/entries.js'

export default {
  watch: ['../datasets/*.md', '../generated/*.json'],
  load() {
    // the description stays on the entry page; the list keeps it only as plain text for the search
    return loadEntries().map(({ content, ...e }) => ({ ...e, text: content.replace(/[`*_#>\[\]()]/g, ' ') }))
  },
}

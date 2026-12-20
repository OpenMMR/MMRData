<script setup>
const props = defineProps({ entry: Object })
const z = props.entry.check?.zenodo ?? {}
const checked = Object.fromEntries((props.entry.check?.files ?? []).map((f) => [f.name, f]))
const files = (z.files ?? []).map((f) => ({ ...f, ...(checked[f.name] ?? { checked: false, reason: 'not in the format' }) }))
  .filter((f) => f.reason !== 'not part of this entry')
const problems = props.entry.check?.problems ?? []
// sandbox DOIs do not resolve; their records are linked directly
const doiUrl = (d) => (String(d).startsWith('10.5072/') ? (z.url ?? '#') : 'https://doi.org/' + d)
const mb = (s) => (s / 1e6).toFixed(1) + ' MB'
import { withBase } from 'vitepress'
const pictures = props.entry.check?.pictures ?? []
const contains = props.entry.check?.contains ?? []
// Citation of the record, of its original (derived data) and of linked records.
const LICENCE_URLS = { 'CC BY 4.0': 'https://creativecommons.org/licenses/by/4.0/', 'CC0 1.0': 'https://creativecommons.org/publicdomain/zero/1.0/',
  'CC BY-NC 4.0': 'https://creativecommons.org/licenses/by-nc/4.0/' }
const LICENCE_TERMS = { 'CC BY 4.0': 'use, share and adapt, with attribution.',
  'CC0 1.0': 'no conditions; attribution is good scientific practice.',
  'CC BY-NC 4.0': 'non-commercial use only, with attribution; the creators may state further terms in the record.' }
const year = (z.publication_date ?? '').slice(0, 4)
const doiLink = (d) => (String(d).startsWith('10.5072/') ? (z.url ?? '') : `https://doi.org/${d}`)
const citation = (c) => `${(c.creators ?? []).join('; ')} (${c.year}). ${c.title}. Zenodo. ${doiLink(c.doi)}`
const own = { creators: z.creators ?? [], year, title: z.title ?? props.entry.title, doi: props.entry.doi }
const derived = props.entry.check?.derivedFrom
const related = props.entry.check?.related ?? []
const bibtex = (key, c) => `@dataset{${key},
  author    = {${(c.creators ?? []).join(' and ')}},
  title     = {${c.title}},
  year      = {${c.year}},
  publisher = {Zenodo},
  doi       = {${c.doi}}
}`
const bib = [bibtex(props.entry.slug, own), derived?.title ? bibtex(props.entry.slug + '-original', derived) : ''].filter(Boolean).join('\n\n')
const first = files.find((f) => f.checked && f.format === 'mmr-measurement')?.name ?? 'run1.mmr'
</script>

<template>
  <div v-if="z.sandbox" class="preview-note">
    Test entry: the record is in the Zenodo sandbox, its DOI is not real.
  </div>
  <div v-if="pictures.length" class="gallery">
    <figure v-for="p in pictures" :key="p.file">
      <img :src="withBase(`/previews/${entry.slug}/${p.file}`)" :alt="p.caption" />
      <figcaption>{{ p.caption }}</figcaption>
    </figure>
  </div>
  <table class="ds-table">
    <tbody>
      <tr><td>DOI</td><td><a :href="doiUrl(entry.doi)">{{ entry.doi }}</a></td></tr>
      <tr v-if="z.creators"><td>Creators</td><td>{{ z.creators.join('; ') }}</td></tr>
      <tr v-if="z.publication_date"><td>Published</td><td>{{ z.publication_date }}<span v-if="z.version">, version {{ z.version }}</span></td></tr>
      <tr v-if="z.licence"><td>Licence</td><td>{{ z.licence }}</td></tr>
      <tr><td>Content</td><td>{{ contains.length ? contains.join(' and ') : 'measurements only' }} <span class="hint">(found in the files)</span></td></tr>
      <tr v-if="entry.purpose?.length"><td>Purpose</td><td>{{ entry.purpose.join(', ') }}</td></tr>
      <tr><td>Sensors</td><td>{{ (entry.sensors ?? []).join(', ') }}</td></tr>
      <tr><td>Group</td><td>{{ entry.group }}</td></tr>
      <tr v-if="entry.check?.system"><td>System</td><td>{{ entry.check.system }}</td></tr>
      <tr><td>Setup</td><td>{{ entry.setup }}</td></tr>
      <tr><td>Contact</td><td>{{ entry.contact }}</td></tr>
      <tr v-if="entry.derivedFrom"><td>Derived from</td><td><a :href="doiUrl(entry.derivedFrom)">{{ entry.derivedFrom }}</a></td></tr>
      <tr v-if="entry.related?.length"><td>Related</td><td><span v-for="(r, i) in entry.related" :key="r"><a :href="doiUrl(r)">{{ r }}</a><span v-if="i < entry.related.length - 1">, </span></span></td></tr>
      <tr v-if="z.url"><td>Download</td><td><a :href="z.url">Zenodo record</a></td></tr>
    </tbody>
  </table>

  <h2>How to cite</h2>
  <p>The data set:</p>
  <p class="cite">{{ citation(own) }}</p>
  <p v-if="z.sandbox" class="hint">A test record in the Zenodo sandbox: its DOI does not resolve.</p>
  <template v-if="derived">
    <p>It is derived from the following data, which should be cited as well:</p>
    <p class="cite">{{ derived.title ? citation(derived) : doiLink(derived.doi) }}</p>
  </template>
  <template v-if="related.length">
    <p>Related:</p>
    <p v-for="r in related" :key="r.doi" class="cite">{{ r.title ? citation(r) : doiLink(r.doi) }}</p>
  </template>
  <p v-if="z.licence">
    Licence: <a :href="LICENCE_URLS[z.licence]">{{ z.licence }}</a>: {{ LICENCE_TERMS[z.licence] }}
  </p>
  <details class="bibtex"><summary>BibTeX</summary><pre>{{ bib }}</pre></details>

  <h2>Files</h2>
  <p v-if="!entry.check">Not checked yet.</p>
  <table v-else>
    <thead><tr><th>File</th><th>Size</th><th>Check</th><th>Content</th></tr></thead>
    <tbody>
      <tr v-for="f in files" :key="f.name">
        <td><code>{{ f.name }}</code></td>
        <td>{{ mb(f.size) }}</td>
        <td :class="!f.checked ? '' : f.valid ? 'badge-ok' : 'badge-bad'">
          {{ !f.checked ? 'not checked (' + f.reason + ')' : f.valid ? `valid, ${f.format} ${f.version}` : 'not valid' }}
        </td>
        <td>
          <span v-if="f.sensors">{{ Object.entries(f.sensors).map(([k, v]) => `${k} (${v})`).join(', ') }}; </span>
          <span v-if="f.frames">{{ f.frames }} frames</span>
          <span v-if="f.samplingFrequency_Hz">, {{ f.samplingFrequency_Hz / 1000 }} kHz</span>
        </td>
      </tr>
    </tbody>
  </table>
  <div v-if="problems.length" class="preview-note">
    <strong>Problems found by the check</strong>
    <ul><li v-for="p in problems" :key="p">{{ p }}</li></ul>
  </div>

  <h2>Reading the data</h2>
  <p>Python (<code>pip install "mmr-data-format @ git+https://github.com/OpenMMR/MMRDataFormat#subdirectory=python"</code>):</p>
  <div class="language-python"><pre><code>import mmrdataformat as mdf
f = mdf.read("{{ first }}")
data = mdf.get(f.tree, "/rx/data")</code></pre></div>
  <p>Julia:</p>
  <div class="language-julia"><pre><code>using MMRDataFormat
r = readFile("{{ first }}")
data = getpath(r.tree, "/rx/data")</code></pre></div>
</template>

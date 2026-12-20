<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { withBase } from 'vitepress'
import { data } from '../../datasets.data.js'

const profile = ref('')
const purpose = ref('')
const content = ref('')
const query = ref('')
const view = ref('cards')
// The address may set the view and the search (?view=table&q=bee), so both can be linked.
onMounted(() => {
  const q = new URLSearchParams(location.search)
  view.value = q.get('view') ?? localStorage.getItem('mmrdata-view') ?? 'cards'
  query.value = q.get('q') ?? ''
})
watch(view, (v) => localStorage.setItem('mmrdata-view', v))

// The picture of an entry: the course of what was sensed for pure sensing data, else the setup with the tracks.
const thumb = (e) => {
  const pics = e.check?.pictures ?? []
  const c = e.check?.contains ?? []
  const sensing = c.includes('sensing') && !c.includes('tracking') ? pics.find((p) => p.file === 'sensing.svg') : null
  return (sensing ?? pics[0])?.file
}
const kind = (e) => { const c = e.check?.contains ?? []; return c.length === 2 ? 'tracking and sensing' : c.length ? c[0] : 'measurements' }
const files = (e) => (e.check?.files ?? []).filter((f) => f.checked && f.format === 'mmr-measurement')
const frames = (e) => files(e).reduce((n, f) => n + (f.frames ?? 0), 0)
const rate = (e) => { const f = files(e)[0]?.samplingFrequency_Hz; return f ? `${(f / 1e3).toFixed(f < 1e4 ? 1 : 0)} kHz` : '' }
const kinds = [...new Set(data.map(kind))].sort()
const profiles = [...new Set(data.flatMap((e) => e.sensors ?? []))].sort()
const purposes = [...new Set(data.flatMap((e) => e.purpose ?? []))].sort()

// Search: every word must occur in the entry (title, description, setup, contact, sensors, content, creators, DOI).
const haystack = (e) => [e.title, e.text, e.setup, e.contact, e.doi, kind(e), ...(e.sensors ?? []), ...(e.purpose ?? []),
  ...(e.check?.zenodo?.creators ?? []), e.check?.zenodo?.licence].join(' ').toLowerCase()
const shown = computed(() => {
  const words = query.value.toLowerCase().split(/\s+/).filter(Boolean)
  return data.filter((e) =>
    (!profile.value || (e.sensors ?? []).includes(profile.value)) &&
    (!purpose.value || (e.purpose ?? []).includes(purpose.value)) &&
    (!content.value || kind(e) === content.value) &&
    words.every((w) => haystack(e).includes(w)))
})
const status = (e) => !e.check ? ['', 'not checked yet'] :
  e.check.problems?.length ? ['badge-bad', 'problems found'] :
  e.check.zenodo?.sandbox ? ['badge-test', 'test record'] : ['badge-ok', 'valid']
</script>

<template>
  <div v-if="!data.length" class="preview-note">
    No data sets yet. The catalogue is a preview while the MMR Data Format is a draft;
    see <a :href="withBase('/contribute')">how to contribute</a>.
  </div>
  <template v-else>
    <div class="toolbar">
      <input v-model="query" class="ds-search" type="search" placeholder="Search: bee, pressure, lc, Philips …" />
      <div class="views">
        <button :class="{ active: view === 'cards' }" @click="view = 'cards'">Cards</button>
        <button :class="{ active: view === 'table' }" @click="view = 'table'">Table</button>
      </div>
    </div>
    <p class="filters">
      Sensor profile
      <select v-model="profile"><option value="">all</option><option v-for="p in profiles" :key="p">{{ p }}</option></select>
      · Content
      <select v-model="content"><option value="">all</option><option v-for="k in kinds" :key="k">{{ k }}</option></select>
      <template v-if="purposes.length">
        · Purpose
        <select v-model="purpose"><option value="">all</option><option v-for="p in purposes" :key="p">{{ p }}</option></select>
      </template>
      <span class="count">{{ shown.length }} of {{ data.length }}</span>
    </p>

    <div v-if="view === 'cards'" class="cards">
      <a v-for="e in shown" :key="e.slug" class="card" :href="withBase(`/datasets/${e.slug}`)">
        <img v-if="thumb(e)" :src="withBase(`/previews/${e.slug}/${thumb(e)}`)" alt="" />
        <div class="card-title">{{ e.title }}</div>
        <div class="chips">
          <span v-for="p in e.sensors ?? []" :key="p" class="chip">{{ p }}</span>
          <span class="chip">{{ kind(e) }}</span>
          <span v-for="p in e.purpose ?? []" :key="p" class="chip">{{ p }}</span>
          <span v-if="e.check?.zenodo?.licence" class="chip">{{ e.check.zenodo.licence }}</span>
        </div>
        <div :class="status(e)[0]" class="card-status">{{ status(e)[1] }}</div>
      </a>
    </div>

    <table v-else class="ds-list">
      <thead>
        <tr><th></th><th>Data set</th><th>Sensors</th><th>Content</th><th>Frames</th><th>Sampling</th><th>Licence</th><th>Check</th></tr>
      </thead>
      <tbody>
        <tr v-for="e in shown" :key="e.slug">
          <td class="thumb"><a :href="withBase(`/datasets/${e.slug}`)"><img v-if="thumb(e)" :src="withBase(`/previews/${e.slug}/${thumb(e)}`)" alt="" /></a></td>
          <td><a :href="withBase(`/datasets/${e.slug}`)">{{ e.title }}</a></td>
          <td>{{ (e.sensors ?? []).join(', ') }}</td>
          <td>{{ kind(e) }}<span v-if="e.purpose?.length"><br />{{ e.purpose.join(', ') }}</span></td>
          <td class="num">{{ frames(e) || '' }}</td>
          <td class="num">{{ rate(e) }}</td>
          <td class="nowrap">{{ e.check?.zenodo?.licence ?? '' }}</td>
          <td class="nowrap" :class="status(e)[0]">{{ status(e)[1] }}</td>
        </tr>
      </tbody>
    </table>
    <p v-if="!shown.length">Nothing matches.</p>
  </template>
</template>

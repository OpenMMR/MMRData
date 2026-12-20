<script setup>
import { computed, ref } from 'vue'
import { withBase } from 'vitepress'
import { data } from '../../datasets.data.js'

const profile = ref('')
const purpose = ref('')
const content = ref('')
// The card picture: the course of what was sensed for pure sensing data, else the setup with the tracks.
const thumb = (e) => {
  const pics = e.check?.pictures ?? []
  const c = e.check?.contains ?? []
  const sensing = c.includes('sensing') && !c.includes('tracking') ? pics.find((p) => p.file === 'sensing.svg') : null
  return (sensing ?? pics[0])?.file
}
const kind = (e) => { const c = e.check?.contains ?? []; return c.length === 2 ? 'tracking and sensing' : c.length ? c[0] : 'measurements' }
const kinds = [...new Set(data.map(kind))].sort()
const profiles = [...new Set(data.flatMap((e) => e.sensors ?? []))].sort()
const purposes = [...new Set(data.flatMap((e) => e.purpose ?? []))].sort()
const shown = computed(() => data.filter((e) =>
  (!profile.value || (e.sensors ?? []).includes(profile.value)) &&
  (!purpose.value || (e.purpose ?? []).includes(purpose.value)) &&
  (!content.value || kind(e) === content.value)))
const status = (e) => !e.check ? ['', 'not checked yet'] :
  e.check.problems?.length ? ['badge-bad', 'problems found'] :
  e.check.zenodo?.sandbox ? ['badge-test', 'test record (sandbox)'] : ['badge-ok', 'valid']
</script>

<template>
  <div v-if="!data.length" class="preview-note">
    No data sets yet. The catalogue is a preview while the MMR Data Format is a draft;
    see <a :href="withBase('/contribute')">how to contribute</a>.
  </div>
  <template v-else>
    <p>
      Sensor profile
      <select v-model="profile"><option value="">all</option><option v-for="p in profiles" :key="p">{{ p }}</option></select>
      · Content
      <select v-model="content"><option value="">all</option><option v-for="k in kinds" :key="k">{{ k }}</option></select>
      <template v-if="purposes.length">
        · Purpose
        <select v-model="purpose"><option value="">all</option><option v-for="p in purposes" :key="p">{{ p }}</option></select>
      </template>
    </p>
    <div class="cards">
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
  </template>
</template>

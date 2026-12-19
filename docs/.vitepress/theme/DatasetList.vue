<script setup>
import { computed, ref } from 'vue'
import { withBase } from 'vitepress'
import { data } from '../../datasets.data.js'

const profile = ref('')
const purpose = ref('')
const profiles = [...new Set(data.flatMap((e) => e.sensors ?? []))].sort()
const purposes = [...new Set(data.flatMap((e) => e.purpose ?? []))].sort()
const shown = computed(() => data.filter((e) =>
  (!profile.value || (e.sensors ?? []).includes(profile.value)) &&
  (!purpose.value || (e.purpose ?? []).includes(purpose.value))))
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
      · Purpose
      <select v-model="purpose"><option value="">all</option><option v-for="p in purposes" :key="p">{{ p }}</option></select>
    </p>
    <table>
      <thead><tr><th>Data set</th><th>Sensors</th><th>Purpose</th><th>Licence</th><th>Check</th></tr></thead>
      <tbody>
        <tr v-for="e in shown" :key="e.slug">
          <td><a :href="withBase(`/datasets/${e.slug}`)">{{ e.title }}</a></td>
          <td>{{ (e.sensors ?? []).join(', ') }}</td>
          <td>{{ (e.purpose ?? []).join(', ') }}</td>
          <td>{{ e.check?.zenodo?.licence ?? '' }}</td>
          <td :class="status(e)[0]">{{ status(e)[1] }}</td>
        </tr>
      </tbody>
    </table>
  </template>
</template>

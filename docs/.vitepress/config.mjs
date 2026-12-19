import { defineConfig } from 'vitepress'

const base = '/MMRData/'

export default defineConfig({
  title: 'mmrdata',
  description: 'A curated catalogue of open data sets of wireless magnetic sensors in the MMR Data Format',
  base,
  head: [['link', { rel: 'icon', type: 'image/svg+xml', href: `${base}logo.svg` }]],
  appearance: false,
  themeConfig: {
    logo: '/logo.svg',
    nav: [
      { text: 'Data sets', link: '/datasets/' },
      { text: 'Contribute', link: '/contribute' },
      { text: 'Format', link: 'https://openmmr.github.io/MMRDataFormat/' },
    ],
    socialLinks: [{ icon: 'github', link: 'https://github.com/OpenMMR/MMRData' }],
    footer: { message: 'Catalogue text CC BY 4.0 · code MIT · each data set under the licence of its Zenodo record' },
  },
})

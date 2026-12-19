import DefaultTheme from 'vitepress/theme'
import DatasetList from './DatasetList.vue'
import DatasetInfo from './DatasetInfo.vue'
import './custom.css'

export default {
  extends: DefaultTheme,
  enhanceApp({ app }) {
    app.component('DatasetList', DatasetList)
    app.component('DatasetInfo', DatasetInfo)
  },
}

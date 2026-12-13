import { Quasar } from 'quasar'
import { createApp } from 'vue'

import '@quasar/extras/material-icons/material-icons.css'
import './quasar.css'
import App from './App.vue'
import { router } from './router'

createApp(App)
  .use(router)
  .use(Quasar, { config: { brand: { primary: '#28553b' } } })
  .mount('#app')

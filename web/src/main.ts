import { createApp } from 'vue'
import App from './App.vue'
import { router } from './router'
import { connectWs } from './api'
import './styles/theme.css'
import './styles/anime-ui.css'

if (location.pathname.startsWith('/overlay')) {
  document.body.classList.add('overlay-body')
}

router.afterEach((to) => {
  if (to.path.startsWith('/overlay')) {
    document.body.classList.add('overlay-body')
  } else {
    document.body.classList.remove('overlay-body')
  }
})

connectWs()
createApp(App).use(router).mount('#app')

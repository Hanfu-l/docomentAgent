import { createRouter, createWebHistory } from 'vue-router'

import { authState, restoreSession } from '../stores/auth'
import HomeView from '../views/HomeView.vue'
import LoginView from '../views/LoginView.vue'
import AgentsView from '../views/AgentsView.vue'
import GenerateView from '../views/GenerateView.vue'
import GenerationsView from '../views/GenerationsView.vue'
import AdminSkillsView from '../views/admin/AdminSkillsView.vue'
import AdminTemplatesView from '../views/admin/AdminTemplatesView.vue'
import AdminModelConfigView from '../views/admin/AdminModelConfigView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', name: 'login', component: LoginView, meta: { public: true } },
    { path: '/', name: 'home', component: HomeView },
    { path: '/agents', name: 'agents', component: AgentsView },
    { path: '/generate', name: 'generate', component: GenerateView },
    { path: '/generations', name: 'generations', component: GenerationsView },
    { path: '/admin/skills', name: 'admin-skills', component: AdminSkillsView, meta: { admin: true } },
    { path: '/admin/templates', name: 'admin-templates', component: AdminTemplatesView, meta: { admin: true } },
    { path: '/admin/model-config', name: 'admin-model-config', component: AdminModelConfigView, meta: { admin: true } },
  ],
})

let sessionRestored = false

router.beforeEach(async (to) => {
  if (!sessionRestored) {
    sessionRestored = true
    await restoreSession()
  }
  if (to.meta.public) return true
  if (!authState.user) return { name: 'login' }
  if (to.meta.admin && authState.user.role !== 'admin') return { name: 'home' }
  return true
})

export default router

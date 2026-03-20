<template>
  <div class="min-h-screen bg-bg text-text flex">
    <!-- Sidebar -->
    <aside class="w-64 border-r border-white/10 bg-panel flex flex-col hidden md:flex">
      <div class="h-16 flex items-center px-6 border-b border-white/10">
        <div class="text-xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-primary to-blue-400">
          Docoment Agent
        </div>
      </div>
      
      <nav class="flex-1 px-4 py-6 space-y-2 overflow-y-auto">
        <RouterLink to="/" class="flex items-center px-3 py-2.5 rounded-lg text-muted hover:text-text hover:bg-white/5 transition-all duration-200" exact-active-class="bg-primary/10 text-primary font-semibold">
          <span class="font-medium">首页</span>
        </RouterLink>
        <RouterLink to="/agents" class="flex items-center px-3 py-2.5 rounded-lg text-muted hover:text-text hover:bg-white/5 transition-all duration-200" active-class="bg-primary/10 text-primary font-semibold">
          <span class="font-medium">智能体</span>
        </RouterLink>
        <RouterLink to="/generate" class="flex items-center px-3 py-2.5 rounded-lg text-muted hover:text-text hover:bg-white/5 transition-all duration-200" active-class="bg-primary/10 text-primary font-semibold">
          <span class="font-medium">生成</span>
        </RouterLink>
        <RouterLink to="/generations" class="flex items-center px-3 py-2.5 rounded-lg text-muted hover:text-text hover:bg-white/5 transition-all duration-200" active-class="bg-primary/10 text-primary font-semibold">
          <span class="font-medium">历史</span>
        </RouterLink>

        <template v-if="isAdmin">
          <div class="pt-6 pb-2 px-3 text-xs font-semibold text-muted uppercase tracking-wider">
            管理中心
          </div>
          <RouterLink to="/admin/skills" class="flex items-center px-3 py-2.5 rounded-lg text-muted hover:text-text hover:bg-white/5 transition-all duration-200" active-class="bg-primary/10 text-primary font-semibold">
            <span>技能管理</span>
          </RouterLink>
          <RouterLink to="/admin/templates" class="flex items-center px-3 py-2.5 rounded-lg text-muted hover:text-text hover:bg-white/5 transition-all duration-200" active-class="bg-primary/10 text-primary font-semibold">
            <span>模板管理</span>
          </RouterLink>
          <RouterLink to="/admin/model-config" class="flex items-center px-3 py-2.5 rounded-lg text-muted hover:text-text hover:bg-white/5 transition-all duration-200" active-class="bg-primary/10 text-primary font-semibold">
            <span>模型配置</span>
          </RouterLink>
        </template>
      </nav>

      <div class="p-4 border-t border-white/10">
        <div v-if="user" class="flex items-center justify-between px-2 py-2">
          <div class="flex flex-col">
            <span class="text-sm font-medium">{{ user.username }}</span>
            <span class="text-xs text-muted">{{ user.role === 'admin' ? '管理员' : '普通用户' }}</span>
          </div>
          <button @click="onLogout" class="text-muted hover:text-red-400 transition-colors" title="退出登录">
            <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
            </svg>
          </button>
        </div>
        <div v-else>
          <RouterLink to="/login" class="btn-primary w-full block text-center">登录</RouterLink>
        </div>
      </div>
    </aside>

    <!-- Main Content -->
    <div class="flex-1 flex flex-col min-w-0">
      <!-- Mobile Header -->
      <header class="h-16 border-b border-white/10 bg-panel flex items-center justify-between px-4 md:hidden">
        <div class="font-bold text-lg text-primary">Docoment Agent</div>
        <div v-if="user" class="flex items-center gap-4">
          <span class="text-sm">{{ user.username }}</span>
          <button @click="onLogout" class="text-sm text-red-400">退出</button>
        </div>
        <RouterLink v-else to="/login" class="text-sm text-primary">登录</RouterLink>
      </header>

      <main class="flex-1 p-6 md:p-8 overflow-y-auto">
        <div class="max-w-6xl mx-auto">
          <RouterView />
        </div>
      </main>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { RouterLink, RouterView } from 'vue-router'

import { authState, logout } from './stores/auth'

const user = computed(() => authState.user)
const isAdmin = computed(() => authState.user?.role === 'admin')

function onLogout() {
  logout()
}
</script>

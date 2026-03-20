<template>
  <div class="max-w-md mx-auto mt-20">
    <div class="card shadow-2xl shadow-primary/5">
      <div class="text-center mb-8">
        <h2 class="text-3xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-primary to-blue-400">
          欢迎回来
        </h2>
        <p class="text-muted mt-2 text-sm">登录以继续使用 Docoment Agent</p>
      </div>
      
      <div class="space-y-5">
        <div>
          <label class="block text-sm font-medium text-muted mb-1.5">用户名</label>
          <input 
            v-model="username" 
            autocomplete="username" 
            class="input-field"
            placeholder="请输入用户名"
          />
        </div>
        <div>
          <label class="block text-sm font-medium text-muted mb-1.5">密码</label>
          <input 
            v-model="password" 
            type="password" 
            autocomplete="current-password" 
            class="input-field"
            placeholder="请输入密码"
            @keyup.enter="onLogin"
          />
        </div>

        <div v-if="error" class="p-3 rounded-lg bg-red-500/10 border border-red-500/20 text-red-400 text-sm">
          {{ error }}
        </div>

        <button 
          type="button" 
          @click="onLogin" 
          :disabled="loading"
          class="btn-primary w-full py-3 mt-4 flex justify-center items-center gap-2"
        >
          <span v-if="loading" class="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin"></span>
          <span>{{ loading ? '登录中...' : '登录' }}</span>
        </button>
      </div>

      <div class="mt-6 text-center text-xs text-muted">
        默认管理员账号由后端启动时创建，用户名/密码可通过环境变量配置。
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'

import { authState, login } from '../stores/auth'

const router = useRouter()
const username = ref('admin')
const password = ref('admin')
const error = ref('')
const loading = computed(() => authState.loading)

async function onLogin() {
  error.value = ''
  try {
    await login({ username: username.value, password: password.value })
    router.push({ name: 'home' })
  } catch (e) {
    error.value = e?.message || '登录失败'
  }
}
</script>

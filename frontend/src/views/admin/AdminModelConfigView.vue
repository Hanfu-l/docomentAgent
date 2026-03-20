<template>
  <div class="card max-w-3xl">
    <div class="flex items-center justify-between mb-6">
      <h2 class="text-2xl font-bold flex items-center gap-2">
        <svg xmlns="http://www.w3.org/2000/svg" class="h-6 w-6 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
        </svg>
        全局模型配置
      </h2>
    </div>

    <div class="space-y-6">
      <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div>
          <label class="block text-sm font-medium text-muted mb-1.5">Provider</label>
          <input v-model="form.provider" class="input-field" placeholder="siliconflow" />
        </div>
        <div>
          <label class="block text-sm font-medium text-muted mb-1.5">Base URL</label>
          <input v-model="form.base_url" class="input-field" placeholder="https://api.siliconflow.cn/v1" />
        </div>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div>
          <label class="block text-sm font-medium text-muted mb-1.5">Model Name</label>
          <input v-model="form.model_name" class="input-field" placeholder="Qwen/Qwen2.5-7B-Instruct" />
        </div>
        <div>
          <label class="block text-sm font-medium text-muted mb-1.5">API Key <span class="text-xs text-orange-400 font-normal">(只写入不回显)</span></label>
          <input v-model="apiKey" type="password" class="input-field" placeholder="sk-..." />
        </div>
      </div>

      <div>
        <label class="block text-sm font-medium text-muted mb-1.5">默认参数 (JSON)</label>
        <textarea v-model="defaultParamsText" class="input-field min-h-[120px] font-mono text-sm" placeholder='{"temperature":0.2,"max_tokens":2048}'></textarea>
      </div>

      <div class="flex items-center gap-4 pt-4 border-t border-white/10">
        <button type="button" class="btn-primary flex items-center gap-2 px-8" @click="save" :disabled="saving">
          <svg v-if="saving" class="animate-spin h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
            <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
            <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
          </svg>
          {{ saving ? '保存中...' : '保存配置' }}
        </button>
        <button type="button" class="btn-secondary" @click="reload" :disabled="saving">重置 / 刷新</button>
      </div>

      <div v-if="error" class="p-3 rounded-lg bg-red-500/10 border border-red-500/20 text-red-400 text-sm">{{ error }}</div>
      
      <div class="text-xs text-muted flex items-center gap-2 mt-4">
        <svg xmlns="http://www.w3.org/2000/svg" class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
        最后更新时间：{{ form.updated_at ? new Date(form.updated_at).toLocaleString() : '-' }}
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'

import { apiFetch } from '../../lib/api'

const form = ref({
  provider: 'siliconflow',
  base_url: '',
  model_name: '',
  updated_at: '',
})
const apiKey = ref('')
const defaultParamsText = ref('{}')
const saving = ref(false)
const error = ref('')

async function reload() {
  error.value = ''
  try {
    const data = await apiFetch('/admin/system/model-config')
    form.value = { ...form.value, ...data }
    defaultParamsText.value = JSON.stringify(data.default_params || {}, null, 2)
    apiKey.value = ''
  } catch (e) {
    error.value = e?.message || '加载失败'
  }
}

async function save() {
  saving.value = true
  error.value = ''
  try {
    const defaultParams = JSON.parse(defaultParamsText.value || '{}')
    const payload = {
      provider: form.value.provider,
      base_url: form.value.base_url,
      model_name: form.value.model_name,
      default_params: defaultParams,
    }
    if ((apiKey.value || '').trim()) payload.api_key = apiKey.value
    const data = await apiFetch('/admin/system/model-config', { method: 'PUT', body: payload })
    form.value = { ...form.value, ...data }
    defaultParamsText.value = JSON.stringify(data.default_params || {}, null, 2)
    apiKey.value = ''
  } catch (e) {
    error.value = e?.message || '保存失败'
  } finally {
    saving.value = false
  }
}

onMounted(reload)
</script>

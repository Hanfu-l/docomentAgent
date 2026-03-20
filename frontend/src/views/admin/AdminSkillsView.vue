<template>
  <div class="grid grid-cols-1 lg:grid-cols-2 gap-6 h-[calc(100vh-8rem)]">
    <div class="card flex flex-col h-full overflow-hidden">
      <div class="flex items-center justify-between mb-4">
        <h2 class="text-xl font-bold">技能管理</h2>
        <button type="button" class="btn-secondary text-sm py-1.5 px-3 flex items-center gap-2" @click="reload" :disabled="loading">
          <svg xmlns="http://www.w3.org/2000/svg" class="h-4 w-4" :class="{'animate-spin': loading}" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
          </svg>
          刷新
        </button>
      </div>

      <div v-if="loading" class="text-muted text-center py-10">加载中...</div>
      
      <div v-else class="flex-1 overflow-y-auto space-y-3 pr-2">
        <div 
          v-for="s in skills" :key="s.id" 
          @click="pick(s)"
          class="p-4 rounded-xl border cursor-pointer transition-all duration-200 group"
          :class="form.id === s.id ? 'bg-primary/20 border-primary/50' : 'bg-white/5 border-white/10 hover:bg-white/10'"
        >
          <div class="flex justify-between items-start gap-4">
            <div>
              <h3 class="font-bold text-white mb-1 flex items-center gap-2">
                {{ s.name }} 
                <span class="text-xs px-1.5 py-0.5 rounded bg-primary/20 text-primary">v{{ s.current_version }}</span>
              </h3>
              <p class="text-xs text-muted mb-2 line-clamp-2">{{ s.description || '暂无描述' }}</p>
              <div class="flex gap-2">
                <span class="text-[10px] px-2 py-0.5 rounded-full border border-white/10" :class="s.status === 'published' ? 'text-green-400' : 'text-orange-400'">
                  {{ s.status === 'published' ? '已发布' : '草稿' }}
                </span>
                <span class="text-[10px] px-2 py-0.5 rounded-full border border-white/10 text-blue-400">
                  {{ s.visibility }}
                </span>
              </div>
            </div>
            <div class="flex gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
              <button v-if="s.status !== 'published'" type="button" class="p-1.5 text-green-400 hover:bg-green-400/10 rounded" @click.stop="publish(s)" title="发布">
                <svg xmlns="http://www.w3.org/2000/svg" class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7" />
                </svg>
              </button>
              <button type="button" class="p-1.5 text-red-400 hover:bg-red-400/10 rounded" @click.stop="remove(s)" title="删除">
                <svg xmlns="http://www.w3.org/2000/svg" class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                </svg>
              </button>
            </div>
          </div>
        </div>
        <div v-if="skills.length === 0" class="text-center py-10 border border-dashed border-white/10 rounded-xl text-muted">
          暂无技能
        </div>
      </div>
      <div v-if="error" class="mt-4 p-3 rounded-lg bg-red-500/10 border border-red-500/20 text-red-400 text-sm">{{ error }}</div>
    </div>

    <div class="card flex flex-col h-full overflow-hidden">
      <h2 class="text-xl font-bold mb-4 pb-4 border-b border-white/10">
        {{ form.id ? '编辑技能' : '创建技能' }}
      </h2>
      
      <div class="flex-1 overflow-y-auto space-y-4 pr-2">
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label class="block text-sm font-medium text-muted mb-1.5">名称</label>
            <input v-model="form.name" class="input-field" placeholder="技能名称" />
          </div>
          <div>
            <label class="block text-sm font-medium text-muted mb-1.5">可见性</label>
            <select v-model="form.visibility" class="input-field bg-bg">
              <option value="public">公开 (Public)</option>
              <option value="private">私有 (Private)</option>
            </select>
          </div>
        </div>

        <div>
          <label class="block text-sm font-medium text-muted mb-1.5">描述</label>
          <input v-model="form.description" class="input-field" placeholder="技能的一句话描述" />
        </div>

        <div>
          <label class="block text-sm font-medium text-muted mb-1.5">标签（逗号分隔）</label>
          <input v-model="tagsText" class="input-field" placeholder="例如：文档,格式化,代码" />
        </div>

        <div class="flex-1 flex flex-col">
          <label class="block text-sm font-medium text-muted mb-1.5">内容（提示词 Prompt）</label>
          <textarea v-model="form.content" class="input-field flex-1 min-h-[200px] font-mono text-sm leading-relaxed" placeholder="输入作为该技能核心逻辑的 System Prompt..."></textarea>
        </div>
      </div>

      <div class="pt-4 mt-4 border-t border-white/10 flex gap-3">
        <button type="button" class="btn-primary flex-1" @click="save" :disabled="saving">
          {{ form.id ? '保存修改' : '创建技能' }}
        </button>
        <button type="button" class="btn-secondary" @click="reset" :disabled="saving">清空表单</button>
      </div>
      <div v-if="saveError" class="mt-4 p-3 rounded-lg bg-red-500/10 border border-red-500/20 text-red-400 text-sm">{{ saveError }}</div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'

import { apiFetch } from '../../lib/api'

const skills = ref([])
const loading = ref(false)
const error = ref('')

const saving = ref(false)
const saveError = ref('')
const tagsText = ref('')

const form = ref({
  id: '',
  name: '',
  description: '',
  visibility: 'public',
  content: '',
})

function reset() {
  form.value = { id: '', name: '', description: '', visibility: 'public', content: '' }
  tagsText.value = ''
  saveError.value = ''
}

function pick(s) {
  form.value = { id: s.id, name: s.name, description: s.description, visibility: s.visibility, content: s.content }
  tagsText.value = (s.tags || []).join(',')
  saveError.value = ''
}

async function reload() {
  loading.value = true
  error.value = ''
  try {
    skills.value = await apiFetch('/admin/skills')
  } catch (e) {
    error.value = e?.message || '加载失败'
  } finally {
    loading.value = false
  }
}

async function save() {
  saving.value = true
  saveError.value = ''
  try {
    const tags = (tagsText.value || '')
      .split(',')
      .map((x) => x.trim())
      .filter(Boolean)
    const payload = { ...form.value, tags }
    if (!form.value.id) {
      await apiFetch('/admin/skills', { method: 'POST', body: payload })
    } else {
      await apiFetch(`/admin/skills/${form.value.id}`, { method: 'PUT', body: payload })
    }
    await reload()
    reset()
  } catch (e) {
    saveError.value = e?.message || '保存失败'
  } finally {
    saving.value = false
  }
}

async function publish(s) {
  error.value = ''
  try {
    await apiFetch(`/admin/skills/${s.id}/publish`, { method: 'POST' })
    await reload()
  } catch (e) {
    error.value = e?.message || '发布失败'
  }
}

async function remove(s) {
  error.value = ''
  try {
    await apiFetch(`/admin/skills/${s.id}`, { method: 'DELETE' })
    await reload()
    if (form.value.id === s.id) reset()
  } catch (e) {
    error.value = e?.message || '删除失败'
  }
}

onMounted(reload)
</script>

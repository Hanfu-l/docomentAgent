<template>
  <div class="grid grid-cols-1 lg:grid-cols-2 gap-6 h-[calc(100vh-6rem)]">
    <div class="card flex flex-col h-full overflow-hidden">
      <div class="flex items-center justify-between mb-4">
        <h2 class="text-xl font-bold">我的智能体</h2>
        <button type="button" class="btn-secondary text-sm py-1.5 px-3 flex items-center gap-2" @click="reload" :disabled="loading">
          <svg xmlns="http://www.w3.org/2000/svg" class="h-4 w-4" :class="{'animate-spin': loading}" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
          </svg>
          刷新
        </button>
      </div>

      <div v-if="loading" class="text-muted text-center py-10">加载中...</div>
      
      <div v-else class="flex-1 overflow-y-auto space-y-4 pr-2">
        <div v-for="a in agents" :key="a.id" class="p-4 rounded-xl border border-white/10 bg-white/5 hover:bg-white/10 transition-colors group">
          <div class="flex justify-between items-start gap-4">
            <div>
              <h3 class="text-lg font-bold text-white mb-1">{{ a.name }}</h3>
              <p class="text-sm text-muted mb-3">{{ a.description || '暂无描述' }}</p>
              <div class="flex gap-3 text-xs">
                <span class="px-2 py-1 bg-black/20 rounded-md border border-white/5 text-muted">
                  模板版本：{{ a.template_version_id }}
                </span>
                <span class="px-2 py-1 bg-black/20 rounded-md border border-white/5 text-muted">
                  技能数：{{ a.skill_version_ids.length }}
                </span>
              </div>
            </div>
            <button 
              type="button" 
              class="text-red-400 hover:text-red-300 opacity-0 group-hover:opacity-100 transition-opacity p-2 hover:bg-red-400/10 rounded-lg" 
              @click="removeAgent(a.id)"
              title="删除"
            >
              <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
              </svg>
            </button>
          </div>
        </div>
        <div v-if="agents.length === 0" class="text-center py-10 border border-dashed border-white/10 rounded-xl text-muted">
          暂无智能体，请在右侧创建
        </div>
      </div>
      <div v-if="error" class="mt-4 p-3 rounded-lg bg-red-500/10 border border-red-500/20 text-red-400 text-sm">{{ error }}</div>
    </div>

    <div class="card flex flex-col h-full overflow-hidden">
      <h2 class="text-xl font-bold mb-4 pb-4 border-b border-white/10">创建智能体</h2>
      
      <div class="flex-1 overflow-y-auto space-y-4 pr-2">
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label class="block text-sm font-medium text-muted mb-1.5">名称</label>
            <input v-model="form.name" class="input-field" placeholder="例如：我的文档助手" />
          </div>
          <div>
            <label class="block text-sm font-medium text-muted mb-1.5">描述</label>
            <input v-model="form.description" class="input-field" placeholder="简要描述用途" />
          </div>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label class="block text-sm font-medium text-muted mb-1.5">模板</label>
            <select v-model="form.template_version_id" class="input-field bg-bg">
              <option value="" disabled>请选择基础模板</option>
              <option v-for="t in templates" :key="t.template_version_id" :value="t.template_version_id">
                {{ t.name }} (v{{ t.version }})
              </option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium text-muted mb-1.5">模型参数覆盖 (JSON)</label>
            <textarea v-model="overridesText" class="input-field h-[42px] min-h-[42px] py-2" placeholder='{"temperature":0.2}'></textarea>
          </div>
        </div>

        <div class="flex-1 flex flex-col">
          <label class="block text-sm font-medium text-muted mb-2">技能（按选择顺序生效）</label>
          <div class="flex-1 overflow-y-auto space-y-2 pr-2 min-h-[150px]">
            <label 
              v-for="s in skills" :key="s.skill_version_id" 
              class="flex items-start gap-3 p-3 rounded-lg border border-white/10 bg-white/5 hover:bg-white/10 cursor-pointer transition-colors"
            >
              <input type="checkbox" :value="s.skill_version_id" v-model="selectedSkills" class="mt-1 w-4 h-4 rounded border-gray-300 text-primary focus:ring-primary bg-bg" />
              <div>
                <div class="font-medium text-white">{{ s.name }} <span class="text-xs text-primary bg-primary/10 px-1 rounded ml-1">v{{ s.version }}</span></div>
                <div class="text-xs text-muted mt-1">{{ s.description }}</div>
              </div>
            </label>
            <div v-if="skills.length === 0" class="text-sm text-muted italic">暂无可用技能（需要管理员先发布技能）</div>
          </div>
        </div>
      </div>

      <div class="pt-4 mt-4 border-t border-white/10 flex gap-3">
        <button type="button" class="btn-primary flex-1" @click="createAgent" :disabled="creating">
          {{ creating ? '创建中...' : '创建智能体' }}
        </button>
        <button type="button" class="btn-secondary" @click="resetForm" :disabled="creating">重置</button>
      </div>
      <div v-if="createError" class="mt-4 p-3 rounded-lg bg-red-500/10 border border-red-500/20 text-red-400 text-sm">{{ createError }}</div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'

import { apiFetch } from '../lib/api'

const agents = ref([])
const skills = ref([])
const templates = ref([])
const loading = ref(false)
const error = ref('')

const creating = ref(false)
const createError = ref('')
const selectedSkills = ref([])
const overridesText = ref('{}')

const form = ref({
  name: '我的文档助手',
  description: '',
  template_version_id: '',
})

async function reload() {
  loading.value = true
  error.value = ''
  try {
    const [a, s, t] = await Promise.all([
      apiFetch('/agents'),
      apiFetch('/catalog/skills'),
      apiFetch('/catalog/templates'),
    ])
    agents.value = a
    skills.value = s
    templates.value = t
    if (!form.value.template_version_id && templates.value.length) {
      form.value.template_version_id = templates.value[0].template_version_id
    }
  } catch (e) {
    error.value = e?.message || '加载失败'
  } finally {
    loading.value = false
  }
}

function resetForm() {
  form.value = { name: '我的文档助手', description: '', template_version_id: '' }
  selectedSkills.value = []
  overridesText.value = '{}'
  createError.value = ''
}

async function createAgent() {
  createError.value = ''
  creating.value = true
  try {
    const overrides = JSON.parse(overridesText.value || '{}')
    const payload = {
      ...form.value,
      skill_version_ids: selectedSkills.value,
      model_overrides: overrides,
    }
    await apiFetch('/agents', { method: 'POST', body: payload })
    await reload()
    resetForm()
  } catch (e) {
    createError.value = e?.message || '创建失败'
  } finally {
    creating.value = false
  }
}

async function removeAgent(id) {
  error.value = ''
  try {
    await apiFetch(`/agents/${id}`, { method: 'DELETE' })
    await reload()
  } catch (e) {
    error.value = e?.message || '删除失败'
  }
}

onMounted(reload)
</script>

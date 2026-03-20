<template>
  <div class="grid grid-cols-1 lg:grid-cols-3 gap-6 h-[calc(100vh-8rem)]">
    <div class="card lg:col-span-1 flex flex-col h-full overflow-hidden">
      <div class="flex items-center justify-between mb-4">
        <h2 class="text-xl font-bold">生成历史</h2>
        <button type="button" class="btn-secondary text-sm py-1.5 px-3 flex items-center gap-2" @click="reload" :disabled="loading">
          <svg xmlns="http://www.w3.org/2000/svg" class="h-4 w-4" :class="{'animate-spin': loading}" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
          </svg>
          刷新
        </button>
      </div>

      <div v-if="loading && generations.length === 0" class="text-muted text-center py-10">加载中...</div>
      
      <div v-else class="flex-1 overflow-y-auto space-y-2 pr-2">
        <div 
          v-for="g in generations" :key="g.id" 
          @click="select(g)"
          class="p-4 rounded-xl border cursor-pointer transition-all duration-200"
          :class="[
            selected?.id === g.id 
              ? 'bg-primary/20 border-primary/50 shadow-[0_0_15px_rgba(124,92,255,0.1)]' 
              : 'bg-white/5 border-white/10 hover:bg-white/10 hover:border-white/20'
          ]"
        >
          <div class="flex justify-between items-start mb-2">
            <div class="font-mono text-xs text-primary truncate mr-2" :title="g.id">{{ g.id.split('-')[0] }}...</div>
            <div class="text-xs text-muted whitespace-nowrap">{{ formatTime(g.created_at) }}</div>
          </div>
          <div class="flex items-center justify-between mt-3">
            <div class="text-xs text-muted truncate max-w-[120px]" :title="g.agent_id">
              Agent: {{ g.agent_id.split('-')[0] }}...
            </div>
            <div class="flex items-center gap-2">
              <span class="text-xs px-2 py-0.5 rounded-full" :class="g.status === 'success' ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400'">
                {{ g.status === 'success' ? '成功' : '失败' }}
              </span>
              <span class="text-xs text-muted">{{ g.latency_ms }}ms</span>
            </div>
          </div>
        </div>
        <div v-if="generations.length === 0" class="text-center py-10 border border-dashed border-white/10 rounded-xl text-muted">
          暂无记录
        </div>
      </div>
      <div v-if="error" class="mt-4 p-3 rounded-lg bg-red-500/10 border border-red-500/20 text-red-400 text-sm">{{ error }}</div>
    </div>

    <div class="card lg:col-span-2 flex flex-col h-full overflow-hidden">
      <div class="flex items-center justify-between mb-4 pb-4 border-b border-white/10">
        <h2 class="text-xl font-bold">详情</h2>
        <div v-if="selected" class="flex gap-4 text-xs text-muted">
          <span>ID: <span class="font-mono text-white">{{ selected.id.split('-')[0] }}</span></span>
          <span>状态: <span :class="selected.status === 'success' ? 'text-green-400' : 'text-red-400'">{{ selected.status }}</span></span>
          <span>耗时: <span class="text-white">{{ selected.latency_ms }}ms</span></span>
        </div>
      </div>

      <div v-if="!selected" class="flex-1 flex items-center justify-center text-muted italic">
        <div class="text-center">
          <svg xmlns="http://www.w3.org/2000/svg" class="h-12 w-12 mx-auto mb-3 opacity-20" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
          选择左侧记录查看详情
        </div>
      </div>

      <div v-else class="flex-1 overflow-y-auto space-y-6 pr-2">
        <div>
          <h3 class="text-sm font-semibold text-muted mb-2 flex items-center gap-2">
            <svg xmlns="http://www.w3.org/2000/svg" class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            输入参数
          </h3>
          <div class="bg-[#0b1020] p-4 rounded-lg border border-white/5 overflow-x-auto">
            <pre class="mono text-xs text-blue-300 whitespace-pre-wrap">{{ JSON.stringify(selected.input, null, 2) }}</pre>
          </div>
        </div>

        <div>
          <h3 class="text-sm font-semibold text-muted mb-2 flex items-center gap-2">
            <svg xmlns="http://www.w3.org/2000/svg" class="h-4 w-4 text-green-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7" />
            </svg>
            输出结果
          </h3>
          <div class="bg-[#0b1020] p-4 rounded-lg border border-white/5 overflow-x-auto min-h-[200px]">
            <pre class="mono text-sm text-gray-300 leading-relaxed whitespace-pre-wrap">{{ selected.output_md || '无内容' }}</pre>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'

import { apiFetch } from '../lib/api'

const generations = ref([])
const selected = ref(null)
const loading = ref(false)
const error = ref('')

function formatTime(v) {
  try {
    return new Date(v).toLocaleString()
  } catch {
    return v
  }
}

async function reload() {
  loading.value = true
  error.value = ''
  try {
    generations.value = await apiFetch('/generations')
    if (selected.value) {
      const full = await apiFetch(`/generations/${selected.value.id}`)
      selected.value = full
    }
  } catch (e) {
    error.value = e?.message || '加载失败'
  } finally {
    loading.value = false
  }
}

async function select(g) {
  error.value = ''
  try {
    selected.value = await apiFetch(`/generations/${g.id}`)
  } catch (e) {
    error.value = e?.message || '加载失败'
  }
}

onMounted(reload)
</script>

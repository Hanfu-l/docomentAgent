<template>
  <div class="h-[calc(100vh-6rem)] flex flex-col max-w-5xl mx-auto pt-2">
    <div class="flex items-center justify-between mb-4">
      <h2 class="text-2xl font-bold flex items-center gap-2">
        <svg xmlns="http://www.w3.org/2000/svg" class="h-6 w-6 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z" />
        </svg>
        AI 对话生成
      </h2>
      <div class="flex items-center gap-2">
        <span class="text-sm text-muted">当前智能体:</span>
        <select v-model="agentId" class="input-field py-1.5 px-3 bg-panel w-48 text-sm border-white/10">
          <option value="" disabled>请选择智能体</option>
          <option v-for="a in agents" :key="a.id" :value="a.id">{{ a.name }}</option>
        </select>
        <button type="button" class="p-2 text-muted hover:text-white transition-colors" @click="reloadAgents" title="刷新智能体列表">
          <svg xmlns="http://www.w3.org/2000/svg" class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
          </svg>
        </button>
      </div>
    </div>

    <!-- Chat History / Result Area -->
    <div ref="chatContainer" class="flex-1 overflow-y-auto p-4 rounded-t-xl border border-white/10 border-b-0 bg-panel/30 flex flex-col gap-4 scroll-smooth">
      <div v-if="!lastInput && !generating" class="flex-1 flex flex-col items-center justify-center text-muted opacity-50 mt-10">
        <svg xmlns="http://www.w3.org/2000/svg" class="h-16 w-16 mb-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
        </svg>
        <p>选择智能体并发送指令开始生成文档</p>
      </div>

      <!-- User Message -->
      <div v-if="lastInput" class="flex justify-end mt-4">
        <div class="bg-primary/90 border border-primary text-white p-5 rounded-2xl rounded-tr-sm max-w-[85%] shadow-md">
          <div v-if="lastInput.topic" class="font-bold mb-2 border-b border-white/20 pb-2 flex items-center gap-2">
            <svg xmlns="http://www.w3.org/2000/svg" class="h-4 w-4 text-white/70" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 8h10M7 12h4m1 8l-4-4H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-3l-4 4z" />
            </svg>
            {{ lastInput.topic }}
          </div>
          <div v-if="lastInput.background" class="text-sm opacity-90 my-2 whitespace-pre-wrap leading-relaxed">{{ lastInput.background }}</div>
          <div v-if="lastInput.instruction" class="text-sm opacity-80 italic mt-2 border-t border-white/20 pt-2">指令: {{ lastInput.instruction }}</div>
          <div v-if="lastInput.attachment_text" class="text-xs opacity-60 mt-2 border-t border-white/20 pt-2 line-clamp-3" :title="lastInput.attachment_text">
            附件: {{ lastInput.attachment_text }}
          </div>
        </div>
      </div>

      <!-- AI Generating Status -->
      <div v-if="generating" class="flex justify-start mt-4 mb-4">
        <div class="bg-panel border border-white/10 text-white p-5 rounded-2xl rounded-tl-sm flex items-center gap-4 shadow-sm">
          <div class="flex gap-1.5">
            <span class="w-2.5 h-2.5 bg-primary rounded-full animate-bounce"></span>
            <span class="w-2.5 h-2.5 bg-primary rounded-full animate-bounce" style="animation-delay: 0.2s"></span>
            <span class="w-2.5 h-2.5 bg-primary rounded-full animate-bounce" style="animation-delay: 0.4s"></span>
          </div>
          <span class="text-sm font-medium text-gray-300">AI 正在思考并生成文档...</span>
        </div>
      </div>

      <!-- AI Response -->
      <div v-if="output && !generating" class="flex justify-start group mt-4 mb-4">
        <div class="bg-panel border border-white/10 text-gray-200 p-6 rounded-2xl rounded-tl-sm w-full max-w-full relative shadow-sm overflow-x-auto">
          <div class="flex items-center justify-between mb-4 pb-3 border-b border-white/10 text-primary font-medium">
            <div class="flex items-center gap-2">
              <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
              </svg>
              生成结果
            </div>
            <button 
              @click="copy" 
              class="flex items-center gap-1.5 px-2 py-1 bg-white/5 hover:bg-white/10 rounded-md transition-colors border border-white/10 text-muted hover:text-white text-xs font-normal"
              title="复制结果"
            >
              <svg xmlns="http://www.w3.org/2000/svg" class="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
              </svg>
              复制内容
            </button>
          </div>
          <pre class="mono text-sm leading-relaxed whitespace-pre-wrap font-sans text-gray-300 w-full">{{ output }}</pre>
        </div>
      </div>

      <div v-if="error" class="flex justify-center">
        <div class="bg-red-500/10 border border-red-500/20 text-red-400 px-4 py-2 rounded-full text-sm">
          生成失败: {{ error }}
        </div>
      </div>
    </div>

    <!-- Input Area -->
    <div class="card p-4 relative shrink-0 z-10 rounded-t-none border-t border-white/5 shadow-[0_-4px_20px_rgba(0,0,0,0.3)]">
      <div class="flex flex-col gap-3">
        <div class="flex flex-col md:flex-row gap-3">
          <input v-model="form.topic" class="input-field flex-1 py-2 text-sm bg-bg" placeholder="主题（必填，如：新功能需求说明）" />
          <input v-model="form.instruction" class="input-field flex-1 py-2 text-sm bg-bg" placeholder="补充指令（选填，如：以评审口吻输出）" />
        </div>
        
        <div class="relative">
          <textarea 
            v-model="form.background" 
            class="input-field w-full min-h-[80px] pr-24 py-3 bg-bg resize-none rounded-b-xl" 
            placeholder="描述详细背景或要求... (Ctrl+Enter 发送)"
            @keydown.ctrl.enter.prevent="doGenerate"
            @keydown.meta.enter.prevent="doGenerate"
          ></textarea>
          
          <div class="absolute bottom-3 right-3 flex items-center gap-2">
            <button 
              type="button"
              class="p-2 text-muted hover:text-primary transition-colors rounded-lg hover:bg-white/5"
              :class="{'text-primary bg-primary/10': showAttachment}"
              title="添加长文本附件"
              @click="showAttachment = !showAttachment"
            >
              <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15.172 7l-6.586 6.586a2 2 0 102.828 2.828l6.414-6.586a4 4 0 00-5.656-5.656l-6.415 6.585a6 6 0 108.486 8.486L20.5 13" />
              </svg>
            </button>
            <button 
              type="button" 
              class="btn-primary p-2 rounded-lg flex items-center justify-center disabled:opacity-50 disabled:cursor-not-allowed" 
              @click="doGenerate" 
              :disabled="generating || !agentId || !form.topic"
              title="发送 (Ctrl+Enter)"
            >
              <svg v-if="generating" class="animate-spin h-5 w-5" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
              </svg>
              <svg v-else xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8"></path>
              </svg>
            </button>
          </div>
        </div>
        
        <!-- Attachment Expandable Area -->
        <div v-if="showAttachment" class="transition-all duration-200 mt-1 border-t border-white/10 pt-3 mb-2">
          <label class="block text-xs font-medium text-muted mb-1.5">长文本附件内容</label>
          <textarea 
            v-model="form.attachment_text" 
            class="input-field w-full min-h-[100px] text-xs font-mono bg-black/20" 
            placeholder="粘贴任何参考资料、代码片段或聊天记录作为附件..."
          ></textarea>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref, nextTick, watch } from 'vue'

import { apiFetch } from '../lib/api'

const agents = ref([])
const agentId = ref('')
const generating = ref(false)
const error = ref('')
const output = ref('')
const showAttachment = ref(false)
const lastInput = ref(null)
const chatContainer = ref(null)

const form = ref({
  topic: '',
  background: '',
  attachment_text: '',
  instruction: '',
})

const scrollToBottom = async () => {
  await nextTick()
  if (chatContainer.value) {
    chatContainer.value.scrollTop = chatContainer.value.scrollHeight
  }
}

watch([output, error, generating], () => {
  scrollToBottom()
})

async function reloadAgents() {
  error.value = ''
  try {
    agents.value = await apiFetch('/agents')
    if (!agentId.value && agents.value.length) {
      agentId.value = agents.value[0].id
    }
  } catch (e) {
    error.value = e?.message || '加载失败'
  }
}

async function doGenerate() {
  if (generating.value || !agentId.value || !form.value.topic) return
  
  error.value = ''
  output.value = ''
  generating.value = true
  lastInput.value = { ...form.value }
  scrollToBottom()
  
  try {
    const data = await apiFetch(`/agents/${agentId.value}/generate`, { method: 'POST', body: form.value })
    output.value = data.output_md
    // 不清空表单，方便用户修改后重新生成
    scrollToBottom()
  } catch (e) {
    error.value = e?.message || '生成失败'
  } finally {
    generating.value = false
    scrollToBottom()
  }
}

async function copy() {
  try {
    await navigator.clipboard.writeText(output.value)
  } catch {}
}

onMounted(reloadAgents)
</script>

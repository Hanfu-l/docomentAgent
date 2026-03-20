<template>
  <div class="space-y-6">
    <div class="card bg-gradient-to-br from-primary/20 to-panel border-primary/20 text-center py-16">
      <h1 class="text-4xl font-extrabold mb-4 text-white">文档生成助手</h1>
      <p class="text-lg text-muted max-w-2xl mx-auto">
        使用管理端维护技能与模板，用户侧创建智能体并基于大模型生成结构化的高质量文档。
      </p>
      <div class="mt-8 flex justify-center gap-4">
        <RouterLink to="/generate" class="btn-primary px-8 py-3 text-lg shadow-lg shadow-primary/20">开始生成</RouterLink>
        <RouterLink to="/agents" class="btn-secondary px-8 py-3 text-lg">我的智能体</RouterLink>
      </div>
    </div>

    <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
      <div class="card hover:border-primary/50 transition-colors">
        <div class="w-12 h-12 rounded-lg bg-blue-500/20 text-blue-400 flex items-center justify-center mb-4">
          <svg xmlns="http://www.w3.org/2000/svg" class="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
          </svg>
        </div>
        <h3 class="text-xl font-bold mb-2">管理技能</h3>
        <p class="text-muted text-sm">作为管理员，您可以配置系统可用的 AI 技能和基础 Prompts。</p>
      </div>
      <div class="card hover:border-primary/50 transition-colors">
        <div class="w-12 h-12 rounded-lg bg-purple-500/20 text-purple-400 flex items-center justify-center mb-4">
          <svg xmlns="http://www.w3.org/2000/svg" class="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 002-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
          </svg>
        </div>
        <h3 class="text-xl font-bold mb-2">组装模板</h3>
        <p class="text-muted text-sm">定义文档生成的标准骨架，将不同技能组合成复杂的文档结构模板。</p>
      </div>
      <div class="card hover:border-primary/50 transition-colors">
        <div class="w-12 h-12 rounded-lg bg-green-500/20 text-green-400 flex items-center justify-center mb-4">
          <svg xmlns="http://www.w3.org/2000/svg" class="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M14 10l-2 1m0 0l-2-1m2 1v2.5M20 7l-2 1m2-1l-2-1m2 1v2.5M14 4l-2-1-2 1M4 7l2-1M4 7l2 1M4 7v2.5M12 21l-2-1m2 1l2-1m-2-1v-2.5M6 18l-2-1v-2.5M18 18l2-1v-2.5" />
          </svg>
        </div>
        <h3 class="text-xl font-bold mb-2">一键生成</h3>
        <p class="text-muted text-sm">用户可选择专属智能体，一键生成符合业务规范的长篇文档。</p>
      </div>
    </div>
  </div>
</template>

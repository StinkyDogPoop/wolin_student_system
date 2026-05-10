<script setup>
/**
 * AgentChat.vue — Agent 智能对话悬浮球 + 聊天弹窗
 *
 * 功能：
 *   1. 右下角悬浮球 (FAB)，带呼吸灯动效
 *   2. 点击弹出/收起聊天窗口
 *   3. 消息展示区（区分用户气泡 / AI 气泡）
 *   4. 输入框 + 发送按钮
 *   5. 模拟 AI 回复（含"Agent 正在思考..."加载态）
 *
 * 接入真实后端：修改 simulateAIReply() 函数为 fetch() 调用即可。
 */
import { ref, nextTick } from 'vue'

// ---- 状态 ----
const visible = ref(false)
const draft = ref('')
const sending = ref(false)
const messages = ref([])
const msgList = ref(null)
const inputEl = ref(null)

// ---- 方法 ----
function toggle() {
  visible.value = !visible.value
  if (visible.value) {
    nextTick(() => {
      inputEl.value?.focus()
      scrollToBottom()
    })
  }
}

async function send() {
  const text = draft.value.trim()
  if (!text || sending.value) return

  // 1) 用户消息上屏
  messages.value.push({ role: 'user', content: text })
  draft.value = ''
  nextTick(() => scrollToBottom())

  // 2) 插入加载占位
  const loadingIdx = messages.value.length
  messages.value.push({ role: 'ai', content: '', loading: true })
  sending.value = true
  nextTick(() => scrollToBottom())

  // 3) 模拟 AI 回复 —— 替换为真实 fetch 调用
  const reply = await simulateAIReply(text)

  // 4) 替换占位为真实回复
  messages.value.splice(loadingIdx, 1, { role: 'ai', content: reply, loading: false })
  sending.value = false
  nextTick(() => {
    scrollToBottom()
    inputEl.value?.focus()
  })
}

/**
 * 模拟 AI 回复 —— 接入真实后端时替换此函数
 *
 * 示例替换：
 *   const res = await fetch('/ai/agent-chat', {
 *     method: 'POST',
 *     headers: { 'Content-Type': 'application/json' },
 *     body: JSON.stringify({ message: userMessage }),
 *   })
 *   const data = await res.json()
 *   return data.reply
 */
function simulateAIReply(userMessage) {
  return new Promise((resolve) => {
    const delay = 800 + Math.random() * 1200

    let reply = '收到您的建议，已为您转达至校长信箱。'
    if (userMessage.includes('学生') || userMessage.includes('成绩')) {
      reply = '已为您查询相关学生数据。如需进一步分析，请前往「学生管理」或「成绩管理」页面查看详细报表。'
    } else if (userMessage.includes('建议') || userMessage.includes('意见')) {
      reply = '感谢你的反馈！我已将你的建议记录下来并转发给相关部门。校长信箱会在 3 个工作日内回复。'
    } else if (userMessage.includes('你好') || userMessage.includes('嗨')) {
      reply = '你好！我是智能助手 Agent，可以帮你查询学生信息、分析成绩数据、提交校长信箱建议等。请问有什么需要？'
    }

    setTimeout(() => resolve(reply), delay)
  })
}

function scrollToBottom() {
  const el = msgList.value
  if (el) el.scrollTop = el.scrollHeight
}
</script>

<template>
  <div class="agent-chat-root">
    <!-- ========== 悬浮球 FAB ========== -->
    <button
      class="agent-fab"
      :class="{ 'is-open': visible }"
      @click="toggle"
      :title="visible ? '收起对话' : '打开智能助手'"
    >
      <!-- 关闭状态：聊天气泡图标 -->
      <svg v-if="!visible" class="fab-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor"
        stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
        <line x1="9" y1="10" x2="15" y2="10"/>
        <line x1="12" y1="7" x2="12" y2="13"/>
      </svg>
      <!-- 打开状态：X 图标 -->
      <svg v-else class="fab-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor"
        stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <line x1="18" y1="6" x2="6" y2="18"/>
        <line x1="6" y1="6" x2="18" y2="18"/>
      </svg>
    </button>

    <!-- ========== 聊天弹窗 ========== -->
    <Transition name="chat-slide">
      <div v-if="visible" class="agent-panel">
        <!-- 头部 -->
        <div class="agent-panel-header">
          <div class="flex items-center gap-3">
            <div class="agent-avatar-sm">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"
                stroke-linecap="round" stroke-linejoin="round" class="w-5 h-5">
                <path d="M12 2a5 5 0 1 0 0 10 5 5 0 0 0 0-10z"/>
                <path d="M12 14c-3.3 0-6 1.8-7.5 4.5"/>
                <circle cx="18" cy="8" r="2"/>
                <path d="M18 11c1.7 0 3 1.3 3 3h-2c0-.6-.4-1-1-1s-1 .4-1 1h-2c0-1.7 1.3-3 3-3z"/>
              </svg>
            </div>
            <div>
              <div class="agent-panel-title">智能助手 Agent</div>
              <div class="agent-panel-subtitle">在线 · 随时为您服务</div>
            </div>
          </div>
          <button class="agent-panel-close" @click="visible = false" title="关闭">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"
              stroke-linecap="round" stroke-linejoin="round" class="w-4 h-4">
              <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
            </svg>
          </button>
        </div>

        <!-- 消息列表 -->
        <div class="agent-message-list" ref="msgList">
          <!-- 欢迎消息 -->
          <div class="agent-msg agent-msg-ai">
            <div class="agent-msg-avatar">AI</div>
            <div class="agent-msg-bubble agent-msg-bubble-ai">
              <p>你好！我是智能助手 👋</p>
              <p class="text-sm opacity-80 mt-1">有什么可以帮助你的？无论是学生信息查询、成绩分析还是提交建议，我都可以协助你。</p>
            </div>
          </div>

          <!-- 历史消息 -->
          <template v-for="(msg, idx) in messages" :key="idx">
            <!-- 用户消息 -->
            <div v-if="msg.role === 'user'" class="agent-msg agent-msg-user">
              <div class="agent-msg-bubble agent-msg-bubble-user">{{ msg.content }}</div>
              <div class="agent-msg-avatar agent-msg-avatar-user">我</div>
            </div>

            <!-- AI 消息 -->
            <div v-else class="agent-msg agent-msg-ai">
              <div class="agent-msg-avatar">AI</div>
              <div class="agent-msg-bubble agent-msg-bubble-ai">
                <template v-if="msg.loading">
                  <div class="agent-thinking">
                    <span>Agent 正在思考</span>
                    <span class="thinking-dots">
                      <span class="dot" v-for="i in 3" :key="i"></span>
                    </span>
                  </div>
                </template>
                <template v-else>{{ msg.content }}</template>
              </div>
            </div>
          </template>
        </div>

        <!-- 输入区域 -->
        <div class="agent-input-area">
          <input
            ref="inputEl"
            v-model="draft"
            type="text"
            class="agent-input"
            placeholder="输入你的问题或建议..."
            @keyup.enter="send"
            :disabled="sending"
          />
          <button
            class="agent-send-btn"
            @click="send"
            :disabled="sending || !draft.trim()"
            title="发送"
          >
            <svg v-if="!sending" viewBox="0 0 24 24" fill="none" stroke="currentColor"
              stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-5 h-5">
              <line x1="22" y1="2" x2="11" y2="13"/>
              <polygon points="22 2 15 22 11 13 2 9 22 2"/>
            </svg>
            <svg v-else class="w-5 h-5 animate-spin" viewBox="0 0 24 24" fill="none"
              stroke="currentColor" stroke-width="2">
              <circle cx="12" cy="12" r="10" stroke-dasharray="32" stroke-dashoffset="32"/>
            </svg>
          </button>
        </div>
      </div>
    </Transition>
  </div>
</template>

<style scoped>
/* ---- 悬浮球 ---- */
.agent-chat-root {
  position: fixed;
  right: 24px;
  bottom: 24px;
  z-index: 9999;
}

.agent-fab {
  width: 56px; height: 56px;
  border: none; border-radius: 50%;
  background: var(--c-fab-bg);
  color: #fff;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: var(--c-fab-shadow);
  transition: transform .25s, box-shadow .25s;
  animation: fab-breathe 2.8s ease-in-out infinite;
}
.agent-fab:hover {
  transform: scale(1.08);
  box-shadow: 0 6px 32px rgba(99,102,241,.5);
}
.agent-fab.is-open { animation: none; }
.fab-icon { width: 26px; height: 26px; }

@keyframes fab-breathe {
  0%, 100% { box-shadow: var(--c-fab-shadow); }
  50% {
    box-shadow: 0 0 0 12px rgba(99,102,241,.08),
                0 4px 24px rgba(99,102,241,.35);
  }
}

/* ---- 聊天面板 ---- */
.agent-panel {
  position: absolute;
  right: 0; bottom: 72px;
  width: 380px;
  max-width: calc(100vw - 48px);
  height: 520px;
  max-height: calc(100vh - 140px);
  background: var(--c-surface);
  border: 1px solid var(--c-border);
  border-radius: 16px;
  box-shadow: var(--shadow-lg);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

/* ---- 其余样式与 index.html 中定义的一致，此处省略 ---- */
</style>

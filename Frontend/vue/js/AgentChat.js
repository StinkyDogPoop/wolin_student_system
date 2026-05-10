/**
 * AgentChat.js — Agent 智能对话悬浮球
 *
 * 角色权限:
 *   学生端: 林黛玉 + 知识库问答 (两个可切换)
 *   教师端: 林黛玉 + 知识库问答 + 教学助手 (三个可切换)
 *
 * 功能:
 *   - 文本对话，调用真实后端 API
 *   - 文件/多媒体上传
 *   - 各 Agent 独立会话管理
 *   - 教师端知识库管理入口
 */

const AgentChat = {
  name: 'AgentChat',

  template: `
    <div class="agent-chat-root">
      <!-- ========== 悬浮球 FAB ========== -->
      <button
        class="agent-fab"
        :class="{ 'is-open': visible }"
        @click="toggle"
        :title="visible ? '收起助手' : '打开智能助手'"
      >
        <svg v-if="!visible" class="fab-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
          <line x1="9" y1="10" x2="15" y2="10"/>
          <line x1="12" y1="7" x2="12" y2="13"/>
        </svg>
        <svg v-else class="fab-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <line x1="18" y1="6" x2="6" y2="18"/>
          <line x1="6" y1="6" x2="18" y2="18"/>
        </svg>
      </button>

      <!-- ========== 聊天面板 ========== -->
      <Transition name="chat-slide">
        <div v-if="visible" class="agent-panel">
          <!-- 头部：Agent Tabs + 关闭按钮 -->
          <div class="agent-panel-header">
            <div class="agent-tabs">
              <button
                v-for="ag in agents"
                :key="ag.key"
                class="agent-tab"
                :class="{ active: currentAgent === ag.key }"
                @click="switchAgent(ag.key)"
              >
                {{ ag.label }}
              </button>
            </div>
            <button class="agent-panel-close" @click="visible = false" title="关闭">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-4 h-4">
                <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
              </svg>
            </button>
          </div>

          <!-- KB 选择器（仅知识库问答） -->
          <div v-if="currentAgent === 'rag'" class="kb-selector-bar">
            <select v-model="selectedKbId" @change="onKbChange" class="kb-select">
              <option value="">-- 默认知识库（课外读物） --</option>
              <option v-for="kb in kbList" :key="kb.kb_id" :value="kb.kb_id">{{ kb.name }} ({{ kb.doc_count || 0 }} 文档)</option>
            </select>
          </div>

          <!-- 消息列表 -->
          <div class="agent-message-list" ref="msgList">
            <!-- 欢迎消息 -->
            <div class="agent-msg agent-msg-ai" v-if="currentMessages.length === 0">
              <div class="agent-msg-avatar">{{ currentAgentInfo.avatar }}</div>
              <div class="agent-msg-bubble agent-msg-bubble-ai">
                <p><strong>{{ currentAgentInfo.label }}</strong></p>
                <p class="text-sm opacity-80 mt-1">{{ currentAgentInfo.welcome }}</p>
              </div>
            </div>

            <template v-for="(msg, idx) in currentMessages" :key="idx">
              <!-- 用户消息 -->
              <div class="agent-msg agent-msg-user" v-if="msg.role === 'user'">
                <div class="agent-msg-bubble agent-msg-bubble-user">{{ msg.content }}</div>
                <div class="agent-msg-avatar agent-msg-avatar-user">我</div>
              </div>

              <!-- AI 消息 -->
              <div class="agent-msg agent-msg-ai" v-else>
                <div class="agent-msg-avatar">{{ currentAgentInfo.avatar }}</div>
                <div class="agent-msg-bubble agent-msg-bubble-ai">
                  <!-- 加载中动画 -->
                  <template v-if="msg.loading">
                    <div class="agent-thinking">
                      <span>Agent 正在思考</span>
                      <span class="thinking-dots">
                        <span class="dot" v-for="i in 3" :key="i"></span>
                      </span>
                    </div>
                  </template>
                  <!-- 正式内容 -->
                  <template v-else>
                    <div v-html="formatMsg(msg.content)"></div>

                    <!-- 林黛玉: 情感标签 -->
                    <span v-if="msg.emotion" class="emotion-tag">{{ emotionLabel(msg.emotion) }}</span>

                    <!-- 林黛玉: 生成图片 -->
                    <div v-if="msg.images && msg.images.length > 0" class="agent-images">
                      <img v-for="(img, i) in msg.images" :key="i" :src="img.url" :alt="img.prompt" class="agent-img" @click="viewImage(img.url)" />
                    </div>

                    <!-- 教学助手: Tool Calls -->
                    <div v-if="msg.toolCalls && msg.toolCalls.length > 0" class="tool-calls">
                      <div class="tool-call-header">工具调用:</div>
                      <div v-for="(tc, i) in msg.toolCalls" :key="i" class="tool-call-item">{{ tc }}</div>
                    </div>

                    <!-- 教学助手: 下载文件 -->
                    <div v-if="msg.downloadFiles && msg.downloadFiles.length > 0" class="download-files">
                      <button v-for="(df, i) in msg.downloadFiles" :key="i" class="action-btn edit" @click="downloadFile(df)">
                        下载 {{ df.filename || df.file_id }}
                      </button>
                    </div>

                    <!-- 知识库问答: 引用 -->
                    <div v-if="msg.references && msg.references.length > 0" class="rag-refs">
                      <div class="rag-refs-header">引用来源 ({{ msg.references.length }})</div>
                      <div v-for="(ref, i) in msg.references.slice(0, 5)" :key="i" class="rag-ref-item">- {{ ref }}</div>
                    </div>
                  </template>
                </div>
              </div>
            </template>
          </div>

          <!-- 多媒体预览 -->
          <div v-if="uploadedFiles.length > 0" class="agent-uploaded-files">
            <div v-for="(f, i) in uploadedFiles" :key="i" class="uploaded-file-tag">
              {{ f.name }}
              <button @click="removeFile(i)" class="uploaded-file-remove">&times;</button>
            </div>
          </div>

          <!-- 输入区域 -->
          <div class="agent-input-area">
            <!-- 文件上传按钮 (林黛玉 & 教学助手) -->
            <button v-if="currentAgentSupportsFiles" class="agent-upload-btn" @click="$refs.fileInput.click()" title="上传文件">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-5 h-5"><path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg>
            </button>
            <input type="file" ref="fileInput" style="display:none" @change="onFileSelect" multiple accept="image/*,video/*,audio/*,.pdf,.doc,.docx,.xls,.xlsx,.csv,.txt,.md" />

            <!-- 语音输入按钮 (林黛玉 & 教学助手) -->
            <button v-if="currentAgentSupportsVoice" class="agent-upload-btn" :class="{ recording: isRecording }" @click="toggleRecording" :title="isRecording ? '点击停止录音' : '语音输入'" :style="isRecording ? { background: '#ef4444', color: '#fff', borderColor: '#ef4444', animation: 'fab-breathe 1.4s ease-in-out infinite' } : {}">
              <svg viewBox="0 0 24 24" fill="currentColor" class="w-5 h-5">
                <path d="M12 14c1.66 0 2.99-1.34 2.99-3L15 5c0-1.66-1.34-3-3-3S9 3.34 9 5v6c0 1.66 1.34 3 3 3zm5.3-3c0 3-2.54 5.1-5.3 5.1S6.7 14 6.7 11H5c0 3.41 2.72 6.23 6 6.72V21h2v-3.28c3.28-.48 6-3.3 6-6.72h-1.7z"/>
              </svg>
            </button>

            <input
              ref="inputEl"
              v-model="draft"
              type="text"
              class="agent-input"
              :placeholder="currentAgentInfo.placeholder"
              @keyup.enter="send"
              :disabled="sending"
            />
            <button class="agent-send-btn" @click="send" :disabled="sending || (!draft.trim() && uploadedFiles.length === 0)" title="发送">
              <svg v-if="!sending" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-5 h-5">
                <line x1="22" y1="2" x2="11" y2="13"/>
                <polygon points="22 2 15 22 11 13 2 9 22 2"/>
              </svg>
              <svg v-else class="w-5 h-5 animate-spin" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="12" cy="12" r="10" stroke-dasharray="32" stroke-dashoffset="32"/>
              </svg>
            </button>
          </div>

          <!-- 知识库管理入口 (仅教师端知识库Agent显示) -->
          <div v-if="currentAgent === 'rag' && isTeacher" class="agent-kb-entry">
            <button class="btn-outline" style="width:100%;font-size:12px;padding:8px" @click="$emit('navigate', 'kb')">
              管理知识库
            </button>
          </div>
        </div>
      </Transition>
    </div>
  `,

  emits: ['navigate'],

  props: {
    isTeacher: { type: Boolean, default: false },
  },

  data() {
    return {
      visible: false,
      draft: '',
      sending: false,
      currentAgent: 'lin',  // lin | rag | teaching
      uploadedFiles: [],

      // 语音录音状态
      isRecording: false,
      mediaRecorder: null,
      audioChunks: [],

      // 各 Agent 独立消息 & session
      sessions: {
        lin: { messages: [], sessionId: null },
        rag: { messages: [], sessionId: localStorage.getItem('rag_session_id') || null },
        teaching: { messages: [], sessionId: null },
      },

      // KB 选择器
      kbList: [],
      selectedKbId: localStorage.getItem('rag_selected_kb_id') || '',
    }
  },

  computed: {
    agents() {
      const list = [
        { key: 'lin', label: '林黛玉', avatar: '黛', welcome: '奴家林黛玉，这厢有礼了。不知你有何心事，说来与我听听？', placeholder: '与黛玉说说话...' },
        { key: 'rag', label: '知识库问答', avatar: '库', welcome: '你好！我是知识库助手，可以基于知识库中的文档为你解答问题。', placeholder: '输入问题，检索知识库...' },
      ]
      if (this.isTeacher) {
        list.push({ key: 'teaching', label: '教学助手', avatar: '教', welcome: '你好！我是教学助手，可以帮你备课、生成资源、分析学情、批量导入数据。', placeholder: '描述教学需求...' })
      }
      return list
    },

    currentAgentInfo() {
      return this.agents.find(a => a.key === this.currentAgent) || this.agents[0]
    },

    currentMessages() {
      return this.sessions[this.currentAgent].messages
    },

    currentAgentSupportsFiles() {
      return this.currentAgent === 'lin' || this.currentAgent === 'teaching'
    },

    currentAgentSupportsVoice() {
      return this.currentAgent === 'lin' || this.currentAgent === 'teaching'
    },
  },

  methods: {
    toggle() {
      this.visible = !this.visible
      if (this.visible) {
        if (this.currentAgent === 'rag') this.loadKBs()
        this.$nextTick(() => {
          this.$refs.inputEl?.focus()
          this.scrollToBottom()
        })
      }
    },

    switchAgent(key) {
      this.currentAgent = key
      if (key === 'rag') this.loadKBs()
      this.$nextTick(() => {
        this.scrollToBottom()
        this.$refs.inputEl?.focus()
      })
    },

    async loadKBs() {
      try {
        const res = await RAGAPI.listKBs()
        this.kbList = (res.data || []).filter(kb => kb.status === 'active')
      } catch (e) {
        // 静默失败
      }
    },

    onKbChange() {
      localStorage.setItem('rag_selected_kb_id', this.selectedKbId)
    },

    onFileSelect(e) {
      const files = Array.from(e.target.files || [])
      this.uploadedFiles.push(...files)
      e.target.value = ''
    },

    removeFile(idx) {
      this.uploadedFiles.splice(idx, 1)
    },

    async send() {
      const text = this.draft.trim()
      if (!text && this.uploadedFiles.length === 0) return
      if (this.sending) return

      const msgContent = text || '[发送了文件]'

      // 1) 用户消息上屏
      this.currentMessages.push({ role: 'user', content: msgContent })
      this.draft = ''
      this.$nextTick(() => this.scrollToBottom())

      // 2) 插入加载占位
      const loadingIdx = this.currentMessages.length
      this.currentMessages.push({ role: 'ai', content: '', loading: true })
      this.sending = true
      this.$nextTick(() => this.scrollToBottom())

      try {
        let result

        if (this.currentAgent === 'lin') {
          result = await this.callLinDaiyu(text)
        } else if (this.currentAgent === 'rag') {
          result = await this.callRAG(text)
        } else if (this.currentAgent === 'teaching') {
          result = await this.callTeaching(text)
        }

        this.currentMessages.splice(loadingIdx, 1, { role: 'ai', ...result, loading: false })
      } catch (e) {
        this.currentMessages.splice(loadingIdx, 1, { role: 'ai', content: '抱歉，请求出错了：' + (e.message || '未知错误'), loading: false })
      } finally {
        this.sending = false
        this.uploadedFiles = []
        this.$nextTick(() => {
          this.scrollToBottom()
          this.$refs.inputEl?.focus()
        })
      }
    },

    // ---- 调用后端 API ----

    async callLinDaiyu(text) {
      const sess = this.sessions.lin
      let result
      if (this.uploadedFiles.length > 0) {
        result = await LinDaiyuAPI.chatWithMedia(text || '请分析这个文件', this.uploadedFiles, sess.sessionId)
      } else {
        result = await LinDaiyuAPI.chat(text, sess.sessionId)
      }
      // 保存 session_id（后端可能返回新的）
      // session 由后端管理，前端只持久化 ID
      return {
        content: result.content || '',
        emotion: result.emotion,
        images: result.images || [],
      }
    },

    async callRAG(text) {
      const sess = this.sessions.rag
      const result = await RAGAPI.ask(text, {
        sessionId: sess.sessionId,
        kbId: this.selectedKbId || null,
      })
      if (result.data && result.data.session_id) {
        sess.sessionId = result.data.session_id
        localStorage.setItem('rag_session_id', sess.sessionId)
      }
      return {
        content: result.answer || result.data?.answer || '未检索到相关内容',
        references: result.references || result.data?.references || [],
      }
    },

    async callTeaching(text) {
      const sess = this.sessions.teaching
      let result
      if (this.uploadedFiles.length > 0) {
        result = await TeachingAPI.chatWithMedia(text || '请处理这个文件', this.uploadedFiles, sess.sessionId)
      } else {
        result = await TeachingAPI.chat(text, sess.sessionId)
      }
      return {
        content: result.content || '',
        toolCalls: result.tool_calls || [],
        downloadFiles: result.download_files || [],
      }
    },

    downloadFile(df) {
      TeachingAPI.downloadFile(df.file_id, df.filename || 'download').catch(e => {
        alert('下载失败：' + (e.message || '未知错误'))
      })
    },

    // ---- 辅助 ----

    formatMsg(text) {
      if (!text) return ''
      return text
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/\n/g, '<br>')
    },

    emotionLabel(emo) {
      const map = { '欢喜': '😊', '悲伤': '😢', '焦虑': '😰', '生气': '😠', '平和': '😌', '思念': '💭' }
      return (map[emo] || '') + (emo || '')
    },

    viewImage(url) {
      window.open(url, '_blank')
    },

    // ---- 语音录音 ----

    async toggleRecording() {
      if (this.isRecording) {
        this.stopRecording()
      } else {
        this.startRecording()
      }
    },

    async startRecording() {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
        this.mediaRecorder = new MediaRecorder(stream)
        this.audioChunks = []

        this.mediaRecorder.ondataavailable = (e) => {
          this.audioChunks.push(e.data)
        }

        this.mediaRecorder.onstop = async () => {
          const audioBlob = new Blob(this.audioChunks, { type: 'audio/wav' })
          const reader = new FileReader()
          reader.onloadend = async () => {
            const base64 = reader.result.split(',')[1]
            try {
              const result = await this.callSpeechToText(base64)
              if (result.success && result.content) {
                const trimmed = this.draft.trim()
                this.draft = trimmed ? trimmed + ' ' + result.content : result.content
                this.$nextTick(() => this.$refs.inputEl?.focus())
              } else {
                alert('语音识别失败: ' + (result.error || '未能识别'))
              }
            } catch (e) {
              alert('语音识别出错: ' + e.message)
            }
          }
          reader.readAsDataURL(audioBlob)
          stream.getTracks().forEach(track => track.stop())
        }

        this.mediaRecorder.start()
        this.isRecording = true
      } catch (e) {
        alert('无法访问麦克风: ' + e.message)
      }
    },

    stopRecording() {
      if (this.mediaRecorder && this.mediaRecorder.state !== 'inactive') {
        this.mediaRecorder.stop()
      }
      this.isRecording = false
    },

    async callSpeechToText(audioBase64) {
      if (this.currentAgent === 'teaching') {
        return TeachingAPI.realtimeSpeechToText(audioBase64, 'wav')
      }
      return LinDaiyuAPI.realtimeSpeechToText(audioBase64, 'wav')
    },

    // ---- 辅助 ----

    scrollToBottom() {
      const el = this.$refs.msgList
      if (el) el.scrollTop = el.scrollHeight
    },
  },
}

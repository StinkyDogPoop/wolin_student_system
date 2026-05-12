/**
 * AgentChat.js — Agent 智能对话悬浮球
 *
 * 角色权限:
 *   学生端: 学生助手 + 知识库问答 (两个可切换)
 *   教师端: 学生助手 + 知识库问答 + 教学助手 (三个可切换)
 *
 * 功能:
 *   - 文本对话，调用真实后端 API
 *   - 文件/多媒体上传
 *   - 各 Agent 独立会话管理
 *   - 教师端知识库管理入口
 *   - 学生助手支持多角色切换（林黛玉/温柔大姐姐等）
 *   - 悬浮球和弹窗可自由拖拽移动
 *   - 弹窗可拉伸调整大小
 */

const AgentChat = {
  name: 'AgentChat',

  template: `
    <div class="agent-chat-root" :style="rootStyle" :data-persona="currentAgent === 'lin' ? currentPersona : null" @mousedown="startRootDrag">
      <!-- ========== 悬浮球 FAB ========== -->
      <button
        class="agent-fab"
        :class="{ 'is-open': visible, 'is-dragging': isDragging }"
        @mousedown.prevent="startFabDrag"
        :title="visible ? '收起助手' : '打开智能助手'"
      >
        <img v-if="!visible" class="fab-icon-img" :src="fabAvatar" alt="智能助手" />
        <svg v-else class="fab-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <line x1="18" y1="6" x2="6" y2="18"/>
          <line x1="6" y1="6" x2="18" y2="18"/>
        </svg>
      </button>

      <!-- ========== 聊天面板 ========== -->
      <Transition name="chat-slide">
        <div v-if="visible" class="agent-panel" :style="panelStyle" @mousedown.stop>
          <!-- 头部：Agent Tabs + 关闭按钮（拖拽把手） -->
          <div class="agent-panel-header" @mousedown="startPanelDrag">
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

          <!-- 角色选择器（仅学生助手） -->
          <div v-if="currentAgent === 'lin' && personaList.length > 1" class="persona-selector-bar">
            <select v-model="currentPersona" @change="onPersonaChange" class="persona-select">
              <option v-for="p in personaList" :key="p.key" :value="p.key">{{ p.name }}</option>
            </select>
          </div>

          <!-- KB 选择器（仅知识库问答） -->
          <div v-if="currentAgent === 'rag'" class="kb-selector-bar">
            <select v-model="selectedKbId" @change="onKbChange" class="kb-select">
              <option value="">-- 默认知识库（课外读物） --</option>
              <option v-for="kb in kbList" :key="kb.kb_id" :value="kb.kb_id">{{ kb.name }} ({{ kb.doc_count || 0 }} 文档)</option>
            </select>
          </div>

          <!-- 求职快捷入口（仅学生助手） -->
          <div v-if="currentAgent === 'lin'" class="agent-quick-actions">
            <button class="agent-quick-btn" :class="{ active: careerMode === 'resume' }" @click="startResumeMode" title="简历诊断、逐字润色、对标JD优化">📄 简历优化</button>
            <div class="agent-mode-dropdown">
              <button class="agent-quick-btn" :class="{ active: careerMode === 'interview' }" @click.stop="toggleInterviewMenu" title="全真模拟面试、实时答题点评">🎯 模拟面试</button>
              <div class="agent-mode-menu" v-if="showInterviewMenu">
                <div class="agent-mode-item" v-for="m in interviewModes" :key="m.key" @click.stop="startInterviewMode(m)">{{ m.label }}</div>
              </div>
            </div>
            <div class="agent-mode-dropdown" v-if="careerMode === 'interview'">
              <button class="agent-quick-btn" @click.stop="toggleChangeMenu">🔄 {{ interviewModeLabel }}</button>
              <div class="agent-mode-menu" v-if="showChangeMenu">
                <div class="agent-mode-item" v-for="m in interviewModes" :key="m.key" @click.stop="switchInterviewMode(m)">{{ m.label }}</div>
              </div>
            </div>
          </div>

          <!-- 消息列表 -->
          <div class="agent-message-list" ref="msgList" @click="closeMenus">
            <!-- 欢迎消息 -->
            <div class="agent-msg agent-msg-ai" v-if="currentMessages.length === 0">
              <div class="agent-msg-avatar">
                <img v-if="isImageUrl(currentAgentInfo.avatar)" :src="currentAgentInfo.avatar" class="agent-avatar-img" :alt="currentAgentInfo.label" />
                <template v-else>{{ currentAgentInfo.avatar }}</template>
              </div>
              <div class="agent-msg-bubble agent-msg-bubble-ai">
                <p><strong>{{ currentAgentInfo.label }}</strong></p>
                <p class="text-sm opacity-80 mt-1">{{ currentWelcome }}</p>
              </div>
            </div>

            <template v-for="(msg, idx) in currentMessages" :key="idx">
              <!-- 用户消息 -->
              <div class="agent-msg agent-msg-user" v-if="msg.role === 'user'">
                <div class="agent-msg-avatar agent-msg-avatar-user">我</div>
                <div class="agent-msg-bubble agent-msg-bubble-user">{{ msg.content }}</div>
              </div>

              <!-- AI 消息 -->
              <div class="agent-msg agent-msg-ai" v-else>
                <div class="agent-msg-avatar">
                  <img v-if="isImageUrl(currentAvatar)" :src="currentAvatar" class="agent-avatar-img" :alt="currentAgentInfo.label" />
                  <template v-else>{{ currentAvatar }}</template>
                </div>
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

                    <!-- 情感标签 -->
                    <span v-if="msg.emotion" class="emotion-tag">{{ emotionLabel(msg.emotion) }}</span>

                    <!-- 生成图片 -->
                    <div v-if="msg.images && msg.images.length > 0" class="agent-images">
                      <template v-for="(img, i) in msg.images" :key="i">
                        <img
                          v-if="isChartImage(img.url)"
                          :src="img.url"
                          :alt="img.prompt"
                          class="agent-chart-img"
                          @click="viewImage(img.url)"
                        />
                        <img
                          v-else
                          :src="img.url"
                          :alt="img.prompt"
                          class="agent-img"
                          @click="viewImage(img.url)"
                        />
                      </template>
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

                    <!-- 知识库问答: 引用已隐藏 -->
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
          <div class="agent-input-area" @click="closeMenus">
            <!-- 文件上传按钮 (学生助手 & 教学助手) -->
            <button v-if="currentAgentSupportsFiles" class="agent-upload-btn" @click="$refs.fileInput.click()" title="上传文件">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-5 h-5"><path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg>
            </button>
            <input type="file" ref="fileInput" style="display:none" @change="onFileSelect" multiple accept="image/*,video/*,audio/*,.pdf,.doc,.docx,.xls,.xlsx,.csv,.txt,.md" />

            <!-- 语音输入按钮 (学生助手 & 教学助手) -->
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
              :placeholder="currentPlaceholder"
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

          <!-- 拉伸调整大小把手（左上角） -->
          <div class="resize-handle" @mousedown.prevent="startResize" title="拖拽调整窗口大小"></div>
        </div>
      </Transition>
    </div>
  `,

  emits: ['navigate'],

  props: {
    isTeacher: { type: Boolean, default: false },
    theme: { type: String, default: 'light' },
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

      // 学生助手多角色
      currentPersona: 'lin_daiyu',
      personaList: [],

      // 求职模式状态
      careerMode: '',
      interviewMode: 'general',
      showInterviewMenu: false,
      showChangeMenu: false,
      interviewModes: [
        { key: 'general', label: '通用面' },
        { key: 'professional', label: '专业面' },
        { key: 'behavioral', label: '行为面' },
        { key: 'stress', label: '压力面' },
        { key: 'group', label: '群面' },
        { key: 'executive', label: '高管终面' },
      ],

      // ---- 拖拽状态 ----
      isDragging: false,
      dragOriginX: 0,
      dragOriginY: 0,
      rootRight: 24,
      rootBottom: 24,

      // ---- 面板拖拽 ----
      isPanelDragging: false,
      panelDragOriginX: 0,
      panelDragOriginY: 0,

      // ---- 拉伸大小 ----
      isResizing: false,
      resizeStartX: 0,
      resizeStartY: 0,
      panelWidth: 420,
      panelHeight: 560,
    }
  },

  computed: {
    agents() {
      const list = [
        { key: 'lin', label: '学生助手', avatar: this.personaAvatar, welcome: this.personaWelcome, placeholder: this.personaPlaceholder },
        { key: 'rag', label: '知识库问答', avatar: '/static/avatars/知识问答.png', welcome: '你好！我是知识库助手，可以基于知识库中的文档为你解答问题。', placeholder: '输入问题，检索知识库...' },
      ]
      if (this.isTeacher) {
        list.push({ key: 'teaching', label: '教学助手', avatar: '/static/avatars/教学助手.png', welcome: '你好！我是教学助手，可以帮你备课、生成资源、分析学情、批量导入数据。', placeholder: '描述教学需求...' })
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

    currentPersonaInfo() {
      return this.personaList.find(p => p.key === this.currentPersona) || {}
    },

    personaAvatar() {
      return this.currentPersonaInfo.avatar || '助'
    },

    personaWelcome() {
      return this.currentPersonaInfo.welcome || '你好！我是学生助手，有什么可以帮你的？'
    },

    personaPlaceholder() {
      return this.currentPersonaInfo.placeholder || '输入消息...'
    },

    currentWelcome() {
      if (this.currentAgent === 'lin') return this.personaWelcome
      return this.currentAgentInfo.welcome
    },

    currentPlaceholder() {
      if (this.currentAgent === 'lin') return this.personaPlaceholder
      return this.currentAgentInfo.placeholder
    },

    currentAvatar() {
      if (this.currentAgent === 'lin') return this.personaAvatar
      return this.currentAgentInfo.avatar
    },

    interviewModeLabel() {
      const m = this.interviewModes.find(x => x.key === this.interviewMode)
      return m ? m.label : '切换模式'
    },

    fabAvatar() {
      if (this.theme === 'pink') return '/static/avatars/粉色ai.png'
      if (this.theme === 'light') return '/static/avatars/蓝色ai.png'
      if (this.theme === 'honglou') return '/static/avatars/红楼ai.jpg'
      return '/static/avatars/ai.png'
    },

    rootStyle() {
      return {
        right: this.rootRight + 'px',
        bottom: this.rootBottom + 'px',
      }
    },

    panelStyle() {
      return {
        width: this.panelWidth + 'px',
        height: this.panelHeight + 'px',
      }
    },
  },

  watch: {
    currentPersona(newVal, oldVal) {
      if (newVal !== oldVal) {
        this.sessions.lin.messages = []
        this.sessions.lin.sessionId = null
      }
    }
  },

  methods: {
    // ==================== 悬浮球拖拽 ====================

    startFabDrag(e) {
      if (e.button !== 0) return
      this.isDragging = true
      this.dragOriginX = e.clientX
      this.dragOriginY = e.clientY
      this._fabStartRight = this.rootRight
      this._fabStartBottom = this.rootBottom
      this._fabMoved = false

      const onMove = (ev) => {
        if (!this.isDragging) return
        const dx = this.dragOriginX - ev.clientX
        const dy = this.dragOriginY - ev.clientY
        if (Math.abs(dx) > 3 || Math.abs(dy) > 3) this._fabMoved = true
        if (this._fabMoved) {
          this.rootRight = Math.max(0, Math.min(window.innerWidth - 56, this._fabStartRight + dx))
          this.rootBottom = Math.max(0, Math.min(window.innerHeight - 56, this._fabStartBottom + dy))
        }
      }
      const onUp = () => {
        this.isDragging = false
        document.removeEventListener('mousemove', onMove)
        document.removeEventListener('mouseup', onUp)
        if (!this._fabMoved) this.toggle()
      }
      document.addEventListener('mousemove', onMove)
      document.addEventListener('mouseup', onUp)
    },

    // ==================== 面板头部拖拽 ====================

    startPanelDrag(e) {
      if (e.button !== 0) return
      const target = e.target
      if (target.closest('button') && !target.closest('.agent-panel-header')) return
      this.isPanelDragging = true
      this.panelDragOriginX = e.clientX
      this.panelDragOriginY = e.clientY
      this._panelStartRight = this.rootRight
      this._panelStartBottom = this.rootBottom

      const onMove = (ev) => {
        if (!this.isPanelDragging) return
        const dx = this.panelDragOriginX - ev.clientX
        const dy = this.panelDragOriginY - ev.clientY
        this.rootRight = Math.max(0, Math.min(window.innerWidth - 56, this._panelStartRight + dx))
        this.rootBottom = Math.max(0, Math.min(window.innerHeight - 56, this._panelStartBottom + dy))
      }
      const onUp = () => {
        this.isPanelDragging = false
        document.removeEventListener('mousemove', onMove)
        document.removeEventListener('mouseup', onUp)
      }
      document.addEventListener('mousemove', onMove)
      document.addEventListener('mouseup', onUp)
    },

    // ==================== 根元素备用拖拽 ====================

    startRootDrag(e) {
      if (e.target === e.currentTarget) {
        this.startFabDrag(e)
      }
    },

    // ==================== 面板拉伸 ====================

    startResize(e) {
      if (e.button !== 0) return
      this.isResizing = true
      this.resizeStartX = e.clientX
      this.resizeStartY = e.clientY
      this._resizeStartWidth = this.panelWidth
      this._resizeStartHeight = this.panelHeight

      const onMove = (ev) => {
        if (!this.isResizing) return
        const dx = ev.clientX - this.resizeStartX
        const dy = ev.clientY - this.resizeStartY
        this.panelWidth = Math.max(320, Math.min(800, this._resizeStartWidth - dx))
        this.panelHeight = Math.max(360, Math.min(800, this._resizeStartHeight - dy))
      }
      const onUp = () => {
        this.isResizing = false
        document.removeEventListener('mousemove', onMove)
        document.removeEventListener('mouseup', onUp)
      }
      document.addEventListener('mousemove', onMove)
      document.addEventListener('mouseup', onUp)
    },

    // ==================== 面板开关 ====================

    toggle() {
      this.visible = !this.visible
      if (this.visible) {
        if (this.currentAgent === 'rag') this.loadKBs()
        if (this.currentAgent === 'lin') this.loadPersonas()
        this.$nextTick(() => {
          this.$refs.inputEl?.focus()
          this.scrollToBottom()
        })
      }
    },

    switchAgent(key) {
      this.currentAgent = key
      if (key === 'rag') this.loadKBs()
      if (key === 'lin') this.loadPersonas()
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

    async loadPersonas() {
      try {
        this.personaList = await LinDaiyuAPI.fetchPersonas()
        if (this.personaList.length > 0 && !this.personaList.find(p => p.key === this.currentPersona)) {
          this.currentPersona = this.personaList[0].key
        }
      } catch (e) {
        // 静默失败，保留当前角色
      }
    },

    onKbChange() {
      localStorage.setItem('rag_selected_kb_id', this.selectedKbId)
    },

    onPersonaChange() {
      // watch 中已处理消息清空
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

      this.currentMessages.push({ role: 'user', content: msgContent })
      this.draft = ''
      this.$nextTick(() => this.scrollToBottom())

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
        result = await UnifiedChatAPI.chatWithMedia(text || '请分析这个文件', this.uploadedFiles, 'lin', sess.sessionId, this.currentPersona)
      } else {
        result = await UnifiedChatAPI.chat(text, 'lin', sess.sessionId, this.currentPersona)
      }
      return {
        content: result.content || '',
        emotion: result.emotion,
        images: result.images || [],
      }
    },

    async callRAG(text) {
      const sess = this.sessions.rag
      const result = await RAGAPI.ask(text, {
        kbId: this.selectedKbId || null,
        sessionId: sess.sessionId || null,
      })
      if (result.data && result.data.session_id) {
        sess.sessionId = result.data.session_id
        localStorage.setItem('rag_session_id', sess.sessionId)
      }
      return {
        content: result.answer || '未检索到相关内容',
        references: result.references || [],
      }
    },

    async callTeaching(text) {
      const sess = this.sessions.teaching
      let result
      if (this.uploadedFiles.length > 0) {
        result = await UnifiedChatAPI.chatWithMedia(text || '请处理这个文件', this.uploadedFiles, 'teaching', sess.sessionId)
      } else {
        result = await UnifiedChatAPI.chat(text, 'teaching', sess.sessionId)
      }
      return {
        content: result.content || '',
        toolCalls: result.tool_calls || [],
        downloadFiles: result.download_files || [],
        images: result.images || [],
      }
    },

    downloadFile(df) {
      TeachingAPI.downloadFile(df.file_id, df.filename || 'download').catch(e => {
        alert('下载失败：' + (e.message || '未知错误'))
      })
    },

    // ---- 辅助 ----

    isImageUrl(url) {
      return url && (url.startsWith('/static/') || url.startsWith('http'))
    },

    isChartImage(url) {
      return url && url.includes('/static/charts/')
    },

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

    scrollToBottom() {
      const el = this.$refs.msgList
      if (el) el.scrollTop = el.scrollHeight
    },

    // ---- 求职快捷入口 ----

    startResumeMode() {
      this.showInterviewMenu = false
      this.showChangeMenu = false
      this.careerMode = 'resume'
      this.draft = '简历优化'
      this.send()
    },

    closeMenus() {
      this.showInterviewMenu = false
      this.showChangeMenu = false
    },

    toggleInterviewMenu() {
      if (this.careerMode === 'interview') {
        // Already in interview mode, show change menu instead
        this.showInterviewMenu = false
        this.showChangeMenu = !this.showChangeMenu
        return
      }
      this.showChangeMenu = false
      this.showInterviewMenu = !this.showInterviewMenu
    },

    startInterviewMode(m) {
      this.interviewMode = m.key
      this.careerMode = 'interview'
      this.showInterviewMenu = false
      this.draft = `开始模拟面试 - ${m.label}`
      this.send()
    },

    toggleChangeMenu() {
      this.showInterviewMenu = false
      this.showChangeMenu = !this.showChangeMenu
    },

    switchInterviewMode(m) {
      this.interviewMode = m.key
      this.showChangeMenu = false
      this.draft = `切换到${m.label}模式`
      this.send()
    },
  },
}

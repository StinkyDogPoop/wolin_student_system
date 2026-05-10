/**
 * KBManagementPage.js — 知识库管理页（教师端）
 * CRUD: 知识库 / 文档 / QA对 / 会话 / 偏好设置 管理
 */
const KBManagementPage = {
  name: 'KBManagementPage',
  template: `
    <div class="page page-kb">
      <div class="page-header">
        <h2 class="page-title">知识库管理</h2>
        <p class="page-desc">管理 RAG 知识库、文档和 QA 对</p>
      </div>

      <!-- Tab 切换 -->
      <div class="login-tabs" style="margin-bottom:20px">
        <button class="login-tab" :class="{ active: tab === 'kbs' }" @click="tab = 'kbs'">知识库</button>
        <button class="login-tab" :class="{ active: tab === 'docs' }" @click="tab = 'docs'">文档</button>
        <button class="login-tab" :class="{ active: tab === 'qa' }" @click="tab = 'qa'">QA对</button>
        <button class="login-tab" :class="{ active: tab === 'sessions' }" @click="tab = 'sessions'">会话</button>
        <button class="login-tab" :class="{ active: tab === 'prefs' }" @click="tab = 'prefs'">偏好设置</button>
      </div>

      <!-- ===== 知识库列表 ===== -->
      <template v-if="tab === 'kbs'">
        <div class="search-bar">
          <button class="btn-primary" @click="openCreateKB">+ 创建知识库</button>
          <button class="btn-outline" @click="loadKBs">刷新</button>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>名称</th><th>领域</th><th>描述</th><th>文档</th><th>切片</th><th>QA数</th><th>状态</th><th>操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="kb in kbs" :key="kb.kb_id">
                <td><strong>{{ kb.name }}</strong></td>
                <td>{{ kb.domain || '-' }}</td>
                <td style="max-width:200px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">{{ kb.description || '-' }}</td>
                <td>{{ kb.doc_count || 0 }}</td>
                <td>{{ kb.chunk_count || 0 }}</td>
                <td>{{ kb.qa_count || 0 }}</td>
                <td>{{ kb.status || '-' }}</td>
                <td>
                  <div class="action-btns">
                    <button class="action-btn edit" @click="openEditKB(kb)">编辑</button>
                    <button class="action-btn edit" @click="selectKB(kb)">管理</button>
                    <button class="action-btn delete" @click="deleteKB(kb)">删除</button>
                  </div>
                </td>
              </tr>
              <tr v-if="kbs.length === 0">
                <td colspan="8" class="empty-cell">暂无知识库</td>
              </tr>
            </tbody>
          </table>
        </div>
      </template>

      <!-- ===== 文档管理 ===== -->
      <template v-if="tab === 'docs'">
        <div class="search-bar">
          <select v-model="selectedKbId" class="search-input" @change="loadDocs">
            <option value="">请选择知识库</option>
            <option v-for="kb in kbs" :key="kb.kb_id" :value="kb.kb_id">{{ kb.name }}</option>
          </select>
          <button class="btn-primary" :disabled="!selectedKbId" @click="$refs.docInput.click()">
            + 上传文档 <span style="font-size:11px;opacity:.7">(PDF/DOCX/MD/TXT)</span>
          </button>
          <input type="file" ref="docInput" style="display:none" @change="doUploadDoc" accept=".pdf,.docx,.md,.txt" />
          <button class="btn-outline" @click="loadDocs">刷新</button>
        </div>

        <!-- 拖拽上传区域 -->
        <div class="drag-drop-zone"
             v-if="selectedKbId"
             :class="{ 'drag-over': dragOver }"
             @dragover.prevent="dragOver = true"
             @dragleave="dragOver = false"
             @drop.prevent="doDropFile">
          <p style="color:var(--c-text-muted);font-size:13px">
            拖拽 PDF/DOCX/MD/TXT 文件到此处，或点击上方按钮选择文件
          </p>
        </div>

        <!-- 分块参数配置 -->
        <div class="search-bar" v-if="selectedKbId && uploadFile" style="margin-top:8px">
          <span style="font-size:12px;color:var(--c-text-secondary)">待上传: {{ uploadFile.name }}</span>
          <select v-model="chunkMethod" class="search-input" style="min-width:100px">
            <option value="recursive">递归分块</option>
            <option value="sliding_window">滑动窗口</option>
          </select>
          <input v-model="chunkSize" class="search-input" style="width:80px" placeholder="块大小" type="number" />
          <input v-model="chunkOverlap" class="search-input" style="width:80px" placeholder="重叠" type="number" />
          <button class="btn-primary" @click="confirmUpload" :disabled="uploading">
            {{ uploading ? '上传中 ' + uploadProgress + '%' : '确认上传' }}
          </button>
          <button class="btn-outline" @click="cancelUpload">取消</button>
        </div>

        <!-- 上传进度条 -->
        <div v-if="uploading" style="margin:8px 0;background:var(--c-border);border-radius:4px;height:6px;overflow:hidden">
          <div :style="{ width: uploadProgress + '%', background: 'var(--c-primary)', height: '100%', transition: 'width .3s' }"></div>
        </div>

        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>文档ID</th><th>文件名</th><th>类型</th><th>大小</th><th>状态</th><th>进度</th><th>切片数</th><th>操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="d in docs" :key="d.doc_id">
                <td style="font-size:11px">{{ d.doc_id }}</td>
                <td>{{ d.original_filename || '-' }}</td>
                <td>{{ d.file_type || '-' }}</td>
                <td>{{ formatFileSize(d.file_size) }}</td>
                <td>
                  <span :style="statusColor(d.status)">{{ d.status || '-' }}</span>
                </td>
                <td>
                  <div v-if="d.progress != null" style="display:flex;align-items:center;gap:4px">
                    <div style="flex:1;background:var(--c-border);border-radius:3px;height:6px;overflow:hidden;min-width:50px">
                      <div :style="{ width: d.progress + '%', background: d.status === 'failed' ? '#dc2626' : d.status === 'completed' ? '#22c55e' : '#3b82f6', height: '100%', transition: 'width .3s' }"></div>
                    </div>
                    <span style="font-size:11px;white-space:nowrap">{{ d.progress }}%</span>
                  </div>
                  <span v-else>-</span>
                </td>
                <td>{{ d.chunk_count || 0 }}</td>
                <td>
                  <div class="action-btns">
                    <button class="action-btn delete" @click="deleteDoc(d)">删除</button>
                  </div>
                </td>
              </tr>
              <tr v-if="docs.length === 0">
                <td colspan="8" class="empty-cell">{{ selectedKbId ? '暂无文档，拖拽文件或点击上传按钮' : '请先选择知识库' }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </template>

      <!-- ===== QA对管理 ===== -->
      <template v-if="tab === 'qa'">
        <div class="search-bar">
          <select v-model="selectedKbId" class="search-input">
            <option value="">请选择知识库</option>
            <option v-for="kb in kbs" :key="kb.kb_id" :value="kb.kb_id">{{ kb.name }}</option>
          </select>
          <button class="btn-primary" @click="showQaModal = true" :disabled="!selectedKbId">+ 批量添加 QA</button>
          <button class="btn-outline" @click="loadQAPairs" :disabled="!selectedKbId">刷新统计</button>
        </div>
        <div v-if="!selectedKbId" class="empty-hint">请先选择知识库</div>
        <div v-else>
          <div class="dash-card" style="margin-bottom:16px">
            <p style="font-size:13px;color:var(--c-text-secondary)">
              当前知识库 QA 对数: <strong>{{ qaCount }}</strong>
            </p>
            <p style="font-size:12px;color:var(--c-text-muted);margin-top:4px">
              使用上方按钮批量添加，格式: 问题 || 答案（每行一对）
            </p>
          </div>
        </div>
      </template>

      <!-- ===== 会话管理 ===== -->
      <template v-if="tab === 'sessions'">
        <div class="search-bar">
          <button class="btn-outline" @click="loadSessions">刷新</button>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>会话ID</th><th>知识库</th><th>标题</th><th>消息数</th><th>创建时间</th><th>操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="s in sessions" :key="s.session_id">
                <td style="font-size:11px">{{ s.session_id }}</td>
                <td>{{ s.kb_id || '-' }}</td>
                <td>{{ s.title || '-' }}</td>
                <td>{{ s.message_count || 0 }}</td>
                <td>{{ s.created_at || '-' }}</td>
                <td>
                  <div class="action-btns">
                    <button class="action-btn edit" @click="viewSessionMessages(s)">查看</button>
                    <button class="action-btn delete" @click="deleteSession(s)">删除</button>
                  </div>
                </td>
              </tr>
              <tr v-if="sessions.length === 0">
                <td colspan="6" class="empty-cell">暂无会话</td>
              </tr>
            </tbody>
          </table>
        </div>
      </template>

      <!-- ===== 偏好设置 ===== -->
      <template v-if="tab === 'prefs'">
        <div class="dash-card" style="max-width:600px">
          <h3 class="dash-card-title">RAG 搜索偏好</h3>
          <form @submit.prevent="savePreferences" class="modal-form">
            <div class="form-field">
              <label>默认知识库</label>
              <select v-model="prefs.default_kb_id" class="form-input">
                <option value="">不设置</option>
                <option v-for="kb in kbs" :key="kb.kb_id" :value="kb.kb_id">{{ kb.name }}</option>
              </select>
            </div>
            <div class="form-field">
              <label>搜索返回数量 (top_k)</label>
              <input v-model="prefs.search_top_k" type="number" min="1" max="20" class="form-input" />
            </div>
            <div class="form-field">
              <label>混合搜索权重 (alpha: 0-1, 越大越重视稠密)</label>
              <input v-model="prefs.search_alpha" type="number" min="0" max="1" step="0.1" class="form-input" />
            </div>
            <div class="form-field">
              <label>
                <input type="checkbox" v-model="prefs.enable_rerank" /> 启用重排序
              </label>
            </div>
            <div class="form-field">
              <label>
                <input type="checkbox" v-model="prefs.enable_query_rewriting" /> 启用查询改写
              </label>
            </div>
            <div class="form-field">
              <label>
                <input type="checkbox" v-model="prefs.enable_memory" /> 启用对话记忆
              </label>
            </div>
            <button type="submit" class="btn-primary" :disabled="saving" style="margin-top:8px">
              {{ saving ? '保存中...' : '保存设置' }}
            </button>
          </form>
        </div>
      </template>

      <!-- 创建/编辑知识库模态框 -->
      <div class="modal-overlay" v-if="showKbModal" @click.self="showKbModal = false">
        <div class="modal-dialog">
          <h3 class="dash-card-title">{{ editingKb ? '编辑知识库' : '创建知识库' }}</h3>
          <form @submit.prevent="doSaveKB" class="modal-form">
            <div class="form-field">
              <label>名称 <span style="color:red">*</span></label>
              <input v-model="kbForm.name" class="form-input" required />
            </div>
            <div class="form-field">
              <label>领域</label>
              <input v-model="kbForm.domain" class="form-input" />
            </div>
            <div class="form-field">
              <label>描述</label>
              <input v-model="kbForm.description" class="form-input" />
            </div>
            <div class="form-field" v-if="!editingKb">
              <label>分块大小 (chunk_size)</label>
              <input v-model="kbForm.chunk_size" type="number" class="form-input" />
            </div>
            <div class="form-field" v-if="!editingKb">
              <label>重叠大小 (chunk_overlap)</label>
              <input v-model="kbForm.chunk_overlap" type="number" class="form-input" />
            </div>
            <div class="modal-actions">
              <button type="button" class="btn-outline" @click="showKbModal = false">取消</button>
              <button type="submit" class="btn-primary" :disabled="saving">{{ saving ? '保存中...' : editingKb ? '更新' : '创建' }}</button>
            </div>
          </form>
        </div>
      </div>

      <!-- 批量添加QA模态框 -->
      <div class="modal-overlay" v-if="showQaModal" @click.self="showQaModal = false">
        <div class="modal-dialog">
          <h3 class="dash-card-title">批量添加 QA 对</h3>
          <p style="font-size:12px;color:var(--c-text-muted);margin-bottom:12px">每行一个 QA 对，格式：问题 || 答案</p>
          <form @submit.prevent="doAddQA" class="modal-form">
            <div class="form-field">
              <textarea v-model="qaText" class="form-input form-textarea" rows="10" placeholder="问题1 || 答案1&#10;问题2 || 答案2&#10;问题3 || 答案3" required></textarea>
            </div>
            <div class="modal-actions">
              <button type="button" class="btn-outline" @click="showQaModal = false">取消</button>
              <button type="submit" class="btn-primary" :disabled="saving">{{ saving ? '添加中...' : '添加' }}</button>
            </div>
          </form>
        </div>
      </div>

      <!-- 会话消息查看模态框 -->
      <div class="modal-overlay" v-if="showSessionModal" @click.self="showSessionModal = false">
        <div class="modal-dialog" style="max-width:700px">
          <h3 class="dash-card-title">会话消息</h3>
          <p style="font-size:12px;color:var(--c-text-muted);margin-bottom:12px">ID: {{ viewingSession?.session_id }}</p>
          <div style="max-height:400px;overflow-y:auto">
            <div v-for="(m, i) in sessionMessages" :key="i" style="margin-bottom:12px;padding:10px;border-radius:8px" :style="{ background: m.role === 'user' ? 'var(--c-primary-bg)' : 'var(--c-surface-hover)' }">
              <strong style="font-size:12px">{{ m.role === 'user' ? '用户' : '助手' }}</strong>
              <p style="font-size:13px;margin-top:4px;white-space:pre-wrap">{{ m.content?.substring(0, 500) }}{{ m.content?.length > 500 ? '...' : '' }}</p>
              <span style="font-size:11px;color:var(--c-text-muted)">{{ m.created_at || '' }}</span>
            </div>
            <p v-if="sessionMessages.length === 0" class="empty-hint">暂无消息</p>
          </div>
          <div class="modal-actions" style="margin-top:12px">
            <button type="button" class="btn-outline" @click="showSessionModal = false">关闭</button>
          </div>
        </div>
      </div>
    </div>
  `,

  emits: ['navigate'],

  data() {
    return {
      tab: 'kbs',
      kbs: [],
      docs: [],
      sessions: [],
      selectedKbId: '',
      saving: false,

      showKbModal: false,
      editingKb: false,
      kbForm: { name: '', domain: '', description: '', chunk_size: 1200, chunk_overlap: 120 },

      showQaModal: false,
      qaText: '',
      qaCount: 0,

      dragOver: false,
      uploadFile: null,
      uploading: false,
      uploadProgress: 0,
      pollingTimer: null,
      chunkMethod: 'recursive',
      chunkSize: 1200,
      chunkOverlap: 120,

      showSessionModal: false,
      viewingSession: null,
      sessionMessages: [],

      prefs: {
        default_kb_id: '',
        search_top_k: 3,
        search_alpha: 0.7,
        enable_rerank: true,
        enable_query_rewriting: true,
        enable_memory: true,
      },
    }
  },

  mounted() {
    this.loadKBs()
    this.loadSessions()
    this.loadPreferences()
  },

  beforeUnmount() {
    this.stopPolling()
  },

  methods: {
    // ========== KB ==========
    async loadKBs() {
      try {
        const res = await RAGAPI.listKBs()
        if (res.code === 200) this.kbs = res.data || []
      } catch (_) {}
    },

    openCreateKB() {
      this.editingKb = false
      this.kbForm = { name: '', domain: '', description: '', chunk_size: 1200, chunk_overlap: 120 }
      this.showKbModal = true
    },

    openEditKB(kb) {
      this.editingKb = true
      this.kbForm = {
        kb_id: kb.kb_id,
        name: kb.name || '',
        domain: kb.domain || '',
        description: kb.description || '',
        chunk_size: kb.chunk_size || 1200,
        chunk_overlap: kb.chunk_overlap || 120,
      }
      this.showKbModal = true
    },

    async doSaveKB() {
      this.saving = true
      try {
        if (this.editingKb) {
          await RAGAPI.updateKB(this.kbForm.kb_id, this.kbForm)
        } else {
          await RAGAPI.createKB(this.kbForm)
        }
        this.showKbModal = false
        this.loadKBs()
      } catch (e) {
        alert(e.message)
      } finally {
        this.saving = false
      }
    },

    async deleteKB(kb) {
      if (!confirm('确定删除知识库 "' + kb.name + '" 吗？此操作不可撤销。')) return
      try {
        await RAGAPI.deleteKB(kb.kb_id)
        if (this.selectedKbId === kb.kb_id) this.selectedKbId = ''
        this.loadKBs()
      } catch (e) {
        alert(e.message)
      }
    },

    selectKB(kb) {
      this.selectedKbId = kb.kb_id
      this.tab = 'docs'
      this.loadDocs()
    },

    // ========== 文档 ==========
    async loadDocs() {
      if (!this.selectedKbId) { this.docs = []; this.stopPolling(); return }
      try {
        const res = await RAGAPI.listDocs(this.selectedKbId)
        if (res.code === 200) this.docs = res.data || []
        const hasProcessing = this.docs.some(d => d.status !== 'completed' && d.status !== 'failed')
        if (hasProcessing && !this.pollingTimer) this.startPolling()
      } catch (_) { this.docs = [] }
    },

    doDropFile(e) {
      this.dragOver = false
      const files = e.dataTransfer?.files
      if (files?.length > 0) {
        this.prepareUpload(files[0])
      }
    },

    doUploadDoc(e) {
      const file = e.target.files[0]
      if (file) this.prepareUpload(file)
    },

    prepareUpload(file) {
      const ext = file.name.split('.').pop().toLowerCase()
      if (!['pdf', 'docx', 'md', 'txt'].includes(ext)) {
        alert('仅支持 PDF、DOCX、MD、TXT 格式')
        return
      }
      this.uploadFile = file
      this.chunkMethod = 'recursive'
      this.chunkSize = 1200
      this.chunkOverlap = 120
    },

    cancelUpload() {
      this.uploadFile = null
      this.$refs.docInput.value = ''
    },

    async confirmUpload() {
      if (!this.uploadFile || !this.selectedKbId) return
      this.uploading = true
      this.uploadProgress = 0
      try {
        await RAGAPI.uploadDoc(this.selectedKbId, this.uploadFile, {
          chunk_method: this.chunkMethod,
          chunk_size: this.chunkSize,
          chunk_overlap: this.chunkOverlap,
        })
        this.uploadProgress = 100
        this.uploadFile = null
        this.$refs.docInput.value = ''
        setTimeout(() => { this.uploading = false }, 500)
        this.loadDocs()
        this.loadKBs()
        this.startPolling()
      } catch (err) {
        alert(err.message)
        this.uploading = false
      }
    },

    startPolling() {
      this.stopPolling()
      this.pollingTimer = setInterval(() => {
        const hasProcessing = this.docs.some(d => d.status !== 'completed' && d.status !== 'failed')
        if (hasProcessing) {
          this.loadDocs()
        } else {
          this.loadDocs()
          this.stopPolling()
        }
      }, 1500)
    },

    stopPolling() {
      if (this.pollingTimer) { clearInterval(this.pollingTimer); this.pollingTimer = null }
    },

    async deleteDoc(d) {
      if (!confirm('确定删除文档 "' + d.original_filename + '" 吗？')) return
      try {
        await RAGAPI.deleteDoc(this.selectedKbId, d.doc_id)
        this.loadDocs()
        this.loadKBs()
      } catch (e) {
        alert(e.message)
      }
    },

    formatFileSize(bytes) {
      if (!bytes) return '-'
      if (bytes < 1024) return bytes + ' B'
      return (bytes / 1024).toFixed(1) + ' KB'
    },

    statusColor(status) {
      const map = { completed: 'var(--c-stat-green)', parsing: '#f59e0b', chunking: '#f59e0b', embedding: '#f59e0b', failed: '#dc2626', uploaded: 'var(--c-text-muted)' }
      return { color: map[status] || 'var(--c-text-muted)', fontWeight: status === 'completed' ? '600' : 'normal' }
    },

    // ========== QA ==========
    async loadQAPairs() {
      if (!this.selectedKbId) return
      try {
        const res = await RAGAPI.getKBStats(this.selectedKbId)
        this.qaCount = res.qa_count ?? res.data?.qa_count ?? 0
      } catch (_) { this.qaCount = '?' }
    },

    async doAddQA() {
      if (!this.selectedKbId) return
      const lines = this.qaText.trim().split('\n').filter(Boolean)
      const pairs = lines.map(line => {
        const idx = line.indexOf('||')
        if (idx < 0) return null
        return { question: line.substring(0, idx).trim(), answer: line.substring(idx + 2).trim() }
      }).filter(Boolean)

      if (pairs.length === 0) {
        alert('未解析到有效的 QA 对，请检查格式')
        return
      }
      this.saving = true
      try {
        await RAGAPI.addQAPairs(this.selectedKbId, pairs)
        this.showQaModal = false
        this.qaText = ''
        alert('成功添加 ' + pairs.length + ' 个 QA 对')
        this.loadQAPairs()
        this.loadKBs()
      } catch (e) {
        alert(e.message)
      } finally {
        this.saving = false
      }
    },

    // ========== 会话 ==========
    loadSessions() {
      RAGAPI.listSessions()
        .then(res => { if (res.code === 200) this.sessions = res.data || [] })
        .catch(() => {})
    },

    async viewSessionMessages(s) {
      this.viewingSession = s
      this.showSessionModal = true
      this.sessionMessages = []
      try {
        const res = await RAGAPI.getSessionMessages(s.session_id)
        if (res.code === 200) this.sessionMessages = res.data || []
      } catch (_) { this.sessionMessages = [] }
    },

    async deleteSession(s) {
      if (!confirm('确定删除该会话吗？')) return
      try {
        await RAGAPI.deleteSession(s.session_id)
        this.loadSessions()
      } catch (e) {
        alert(e.message)
      }
    },

    // ========== 偏好 ==========
    async loadPreferences() {
      try {
        const res = await RAGAPI.getPreferences()
        if (res.code === 200 && res.data) {
          this.prefs = { ...this.prefs, ...res.data }
          if (res.data.preferred_kbs && Array.isArray(res.data.preferred_kbs)) {
            this.prefs.preferred_kbs = res.data.preferred_kbs
          }
        }
      } catch (_) {}
    },

    async savePreferences() {
      this.saving = true
      try {
        await RAGAPI.updatePreferences(this.prefs)
        alert('偏好设置已保存')
      } catch (e) {
        alert(e.message)
      } finally {
        this.saving = false
      }
    },
  },
}

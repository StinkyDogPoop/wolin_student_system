/**
 * DashboardPage.js — 仪表盘（教师端）
 * 显示系统概览统计 + 快捷操作
 */

const DashboardPage = {
  name: 'DashboardPage',
  template: `
    <div class="page page-dashboard">
      <div class="page-header">
        <h2 class="page-title">仪表盘</h2>
        <p class="page-desc">欢迎回来，{{ userName }}（{{ roleName }}）</p>
      </div>

      <!-- 统计卡片 -->
      <div class="stats-cards">
        <div class="stat-card">
          <div class="stat-card-icon blue">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-6 h-6"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
          </div>
          <div class="stat-card-body">
            <div class="stat-card-value">{{ stats.studentCount }}</div>
            <div class="stat-card-label">在校学生</div>
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-card-icon green">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-6 h-6"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>
          </div>
          <div class="stat-card-body">
            <div class="stat-card-value">{{ stats.teacherCount }}</div>
            <div class="stat-card-label">教师人数</div>
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-card-icon purple">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-6 h-6"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/></svg>
          </div>
          <div class="stat-card-body">
            <div class="stat-card-value">{{ stats.classCount }}</div>
            <div class="stat-card-label">班级数量</div>
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-card-icon orange">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-6 h-6"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>
          </div>
          <div class="stat-card-body">
            <div class="stat-card-value">{{ stats.employedCount }}</div>
            <div class="stat-card-label">已就业学生</div>
          </div>
        </div>
      </div>

      <!-- 快捷操作 + Agent 提示 -->
      <div class="dash-grid">
        <div class="dash-card">
          <h3 class="dash-card-title">快捷操作</h3>
          <div class="quick-actions">
            <button class="quick-action-btn" @click="$emit('navigate', 'students')">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-5 h-5"><path d="M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="8.5" cy="7" r="4"/><line x1="20" y1="8" x2="20" y2="14"/><line x1="23" y1="11" x2="17" y2="11"/></svg>
              <span>添加学生</span>
            </button>
            <button class="quick-action-btn" @click="$emit('navigate', 'scores')">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-5 h-5"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>
              <span>录入成绩</span>
            </button>
            <button class="quick-action-btn" @click="$emit('navigate', 'employment')">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-5 h-5"><path d="M21 13.255A23.93 23.93 0 0 1 12 15c-3.183 0-6.22-.62-9-1.745"/><path d="M16 6V4a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v2"/><rect x="2" y="9" width="20" height="14" rx="2"/><circle cx="12" cy="13" r="2"/></svg>
              <span>就业管理</span>
            </button>
            <button class="quick-action-btn" @click="$emit('navigate', 'classes')">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-5 h-5"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/></svg>
              <span>班级管理</span>
            </button>
          </div>
        </div>

        <div class="dash-card">
          <h3 class="dash-card-title">智能助手</h3>
          <p style="font-size:13px;color:var(--c-text-secondary);margin-bottom:12px">
            点击右下角<strong>悬浮球</strong>打开智能助手，可以使用以下功能：
          </p>
          <div class="activity-list">
            <div class="activity-item">
              <div class="activity-dot add"></div>
              <div class="activity-content"><p>学生助手 Agent — 多角色智能对话、心理健康预警、数据查询</p></div>
            </div>
            <div class="activity-item">
              <div class="activity-dot score"></div>
              <div class="activity-content"><p>知识库问答 — 基于文档的知识检索与问答</p></div>
            </div>
            <div class="activity-item" v-if="isTeacher">
              <div class="activity-dot mail"></div>
              <div class="activity-content"><p>教学助手 — 备课、资源生成、批量数据导入</p></div>
            </div>
          </div>
        </div>
      </div>
    </div>
  `,

  emits: ['navigate'],

  props: {
    userName: { type: String, default: '管理员' },
    isTeacher: { type: Boolean, default: false },
  },

  data() {
    return {
      stats: { studentCount: '-', teacherCount: '-', classCount: '-', employedCount: '-' },
    }
  },

  computed: {
    roleName() {
      return this.isTeacher ? '教师' : '学生'
    },
  },

  mounted() {
    this.loadStats()
  },

  methods: {
    async loadStats() {
      // 学生总数
      try {
        const stuRes = await StudentAPI.query({ limit: 1 })
        if (stuRes.code === 200) this.stats.studentCount = stuRes.total || stuRes.data?.length || '-'
      } catch (_) {}

      // 教师总数
      try {
        const tcRes = await TeacherAPI.query({ page: 1, size: 1 })
        if (tcRes.code === 200) this.stats.teacherCount = tcRes.total || tcRes.data?.length || '-'
      } catch (_) {}

      // 班级总数
      try {
        const clsRes = await ClassAPI.query({ limit: 1 })
        if (clsRes.code === 200) this.stats.classCount = clsRes.total || clsRes.data?.length || '-'
      } catch (_) {}

      // 已就业（通过查询就业信息获取）
      try {
        const empRes = await EmploymentAPI.query({})
        if (empRes.code === 200) {
          const list = Array.isArray(empRes.data) ? empRes.data : (empRes.data ? [empRes.data] : [])
          this.stats.employedCount = list.length || '-'
        }
      } catch (_) {}
    },
  },
}

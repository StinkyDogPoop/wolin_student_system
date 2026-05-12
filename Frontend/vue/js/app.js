/**
 * app.js — 沃林学生管理系统 Vue 3 应用入口
 *
 * 组件树:
 *   App
 *   ├── TopNav        顶部导航栏（Logo、主题切换、用户信息、退出）
 *   ├── Sidebar       侧边栏菜单（角色自适应）
 *   ├── MainContent   内容区（按路由切换页面）
 *   │   ├── DashboardPage       仪表盘
 *   │   ├── StudentPage         学生管理（教师）
 *   │   ├── TeacherPage         教师管理（教师）
 *   │   ├── ClassPage           班级管理（教师）
 *   │   ├── ScorePage           成绩管理（教师）
 *   │   ├── EmploymentPage      就业管理（教师）
 *   │   ├── StudentProfilePage  个人信息（学生）
 *   │   ├── MailboxPage         校长信箱
 *   │   └── KBManagementPage    知识库管理（教师）
 *   └── AgentChat     悬浮球 + 智能对话（角色自适应）
 */

// ==================== 顶部导航栏 ====================
const TopNav = {
  name: 'TopNav',
  template: `
    <header class="topnav">
      <div class="topnav-left">
        <button class="topnav-menu-btn" @click="$emit('toggle-sidebar')" title="菜单">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-5 h-5">
            <line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="18" x2="21" y2="18"/>
          </svg>
        </button>
        <div class="topnav-title">
          <span class="topnav-logo">W</span>
          <span class="topnav-text">沃林学生管理系统</span>
        </div>
      </div>

      <div class="topnav-right">
        <!-- 主题切换下拉 -->
        <div class="theme-switcher" ref="themeMenu">
          <button class="theme-btn" @click="open = !open" title="切换主题">
            <svg v-if="theme.current === 'light'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-5 h-5">
              <circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/>
            </svg>
            <svg v-else-if="theme.current === 'dark'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-5 h-5">
              <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>
            </svg>
            <svg v-else-if="theme.current === 'honglou'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-5 h-5">
              <circle cx="12" cy="12" r="3"/><circle cx="7" cy="9" r="1.5"/><circle cx="17" cy="9" r="1.5"/><circle cx="7" cy="15" r="1.5"/><circle cx="17" cy="15" r="1.5"/><circle cx="12" cy="7" r="1.5"/><circle cx="12" cy="17" r="1.5"/>
            </svg>
            <svg v-else viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-5 h-5">
              <path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/>
            </svg>
          </button>

          <Transition name="fade">
            <div v-if="open" class="theme-dropdown">
              <div
                v-for="t in theme.themes"
                :key="t"
                class="theme-option"
                :class="{ active: t === theme.current }"
                @click="theme.switchTo(t); open = false"
              >
                <span class="theme-dot" :class="'dot-' + t"></span>
                <span>{{ theme.themeLabels[t] }}</span>
                <svg v-if="t === theme.current" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-4 h-4 ml-auto">
                  <polyline points="20 6 9 17 4 12"/>
                </svg>
              </div>
            </div>
          </Transition>
        </div>

        <!-- 用户头像 -->
        <div class="admin-avatar" :title="userDisplayName">
          <div class="avatar-circle">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-5 h-5">
              <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
              <circle cx="12" cy="7" r="4"/>
            </svg>
          </div>
          <span class="admin-name">{{ userDisplayName }} ({{ isTeacher ? '教师' : '学生' }})</span>
        </div>

        <!-- 退出按钮 -->
        <button class="btn-outline" style="padding:5px 12px;font-size:12px;color:#ef4444" @click="doLogout">退出</button>
      </div>
    </header>
  `,

  props: {
    theme: { type: Object, required: true },
    isTeacher: { type: Boolean, default: false },
    userName: { type: String, default: '' },
  },

  emits: ['toggle-sidebar', 'logout'],

  data() {
    return {
      open: false,
    }
  },

  computed: {
    userDisplayName() {
      return this.userName || TokenManager.getUser() || '用户'
    },
  },

  mounted() {
    document.addEventListener('click', this.onClickOutside)
  },

  beforeUnmount() {
    document.removeEventListener('click', this.onClickOutside)
  },

  methods: {
    onClickOutside(e) {
      if (this.$refs.themeMenu && !this.$refs.themeMenu.contains(e.target)) {
        this.open = false
      }
    },

    doLogout() {
      TokenManager.remove()
      this.$emit('logout')
    },
  },
}

// ==================== 侧边栏 ====================
const Sidebar = {
  name: 'Sidebar',
  template: `
    <aside class="sidebar" :class="{ collapsed: !open }">
      <nav class="sidebar-nav">
        <a
          v-for="item in visibleMenu"
          :key="item.id"
          class="sidebar-item"
          :class="{ active: currentPage === item.id }"
          @click.prevent="$emit('navigate', item.id)"
          href="#"
        >
          <span class="sidebar-icon" v-html="item.icon"></span>
          <span class="sidebar-label" v-show="open">{{ item.label }}</span>
        </a>
      </nav>

      <div class="sidebar-footer" v-show="open">
        <div class="sidebar-version">v3.0 · Vue Edition</div>
      </div>
    </aside>
  `,

  props: {
    open: { type: Boolean, default: true },
    currentPage: { type: String, default: 'dashboard' },
    isTeacher: { type: Boolean, default: false },
    theme: { type: String, default: 'light' },
  },

  emits: ['navigate'],

  setup(props) {
    const isHonglou = Vue.computed(() => props.theme === 'honglou')

    // ---- 通用 SVG 图标 ----
    const icons = {
      dashboard: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/></svg>',
      students: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>',
      teachers: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>',
      classes: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="7" width="20" height="14" rx="2" ry="2"/><path d="M16 7V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v2"/></svg>',
      scores: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>',
      employment: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 13.255A23.93 23.93 0 0 1 12 15c-3.183 0-6.22-.62-9-1.745"/><path d="M16 6V4a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v2"/><rect x="2" y="9" width="20" height="14" rx="2"/></svg>',
      mailbox: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"/><polyline points="22,6 12,13 2,6"/></svg>',
      profile: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>',
    }

    // 红楼古风标签
    const honglouLabels = {
      dashboard: '大观园总览',
      students: '潇湘馆',
      teachers: '蘅芜苑',
      classes: '秋爽斋',
      scores: '稻香村',
      employment: '梨香院',
      mailbox: '省亲别墅',
      profile: '我的玉牒',
    }

    // 默认标签
    const defaultLabels = {
      dashboard: '仪表盘',
      students: '学生管理',
      teachers: '教师管理',
      classes: '班级管理',
      scores: '成绩管理',
      employment: '就业管理',
      mailbox: '校长信箱',
      profile: '我的信息',
    }

    function menuLabel(id) {
      return isHonglou.value ? (honglouLabels[id] || defaultLabels[id]) : defaultLabels[id]
    }

    // 教师端全菜单
    const teacherMenu = Vue.computed(() => [
      { id: 'dashboard', label: menuLabel('dashboard'), icon: icons.dashboard },
      { id: 'students', label: menuLabel('students'), icon: icons.students },
      { id: 'teachers', label: menuLabel('teachers'), icon: icons.teachers },
      { id: 'classes', label: menuLabel('classes'), icon: icons.classes },
      { id: 'scores', label: menuLabel('scores'), icon: icons.scores },
      { id: 'employment', label: menuLabel('employment'), icon: icons.employment },
      { id: 'mailbox', label: menuLabel('mailbox'), icon: icons.mailbox },
    ])

    // 学生端精简菜单
    const studentMenu = Vue.computed(() => [
      { id: 'profile', label: menuLabel('profile'), icon: icons.profile },
      { id: 'mailbox', label: menuLabel('mailbox'), icon: icons.mailbox },
    ])

    const visibleMenu = Vue.computed(() => props.isTeacher ? teacherMenu.value : studentMenu.value)

    return { visibleMenu }
  },
}

// ==================== 主布局 ====================
const AppLayout = {
  name: 'AppLayout',

  template: `
    <div class="app-layout">
      <!-- 未登录 → 登录页 -->
      <LoginPage v-if="!loggedIn" @login-success="onLoginSuccess" />

      <!-- 已登录 → 主界面 -->
      <template v-else>
        <TopNav
          :theme="theme"
          :is-teacher="isTeacher"
          :user-name="userName"
          @toggle-sidebar="sidebarOpen = !sidebarOpen"
          @logout="onLogout"
        />
        <div class="app-body">
          <Sidebar
            :open="sidebarOpen"
            :current-page="currentPage"
            :is-teacher="isTeacher"
            :theme="currentTheme"
            @navigate="navigate"
          />
          <main class="main-content" :class="{ expanded: !sidebarOpen }">
            <!-- 教师仪表盘 -->
            <DashboardPage v-if="currentPage === 'dashboard' && isTeacher" :user-name="userName" :is-teacher="isTeacher" :theme="currentTheme" @navigate="navigate" />
            <!-- 学生个人信息 -->
            <StudentProfilePage v-if="currentPage === 'profile' && !isTeacher" />
            <!-- 管理页面（仅教师） -->
            <StudentPage v-if="currentPage === 'students' && isTeacher" />
            <TeacherPage v-if="currentPage === 'teachers' && isTeacher" />
            <ClassPage v-if="currentPage === 'classes' && isTeacher" />
            <ScorePage v-if="currentPage === 'scores' && isTeacher" />
            <EmploymentPage v-if="currentPage === 'employment' && isTeacher" />
            <!-- 通用页面 -->
            <MailboxPage v-if="currentPage === 'mailbox'" />
            <KBManagementPage v-if="currentPage === 'kb' && isTeacher" @navigate="navigate" />
          </main>
        </div>
        <AgentChat :is-teacher="isTeacher" :theme="currentTheme" @navigate="navigate" />
      </template>
    </div>
  `,

  components: {
    TopNav,
    Sidebar,
    LoginPage,
    DashboardPage,
    StudentProfilePage,
    StudentPage,
    TeacherPage,
    ClassPage,
    ScorePage,
    EmploymentPage,
    MailboxPage,
    KBManagementPage,
    AgentChat,
  },

  setup() {
    const sidebarOpen = Vue.ref(true)
    const currentPage = Vue.ref('dashboard')
    const loggedIn = Vue.ref(false)
    const isTeacher = Vue.ref(false)
    const userName = Vue.ref('')
    const theme = useTheme()

    // 检查已有登录态
    if (TokenManager.isLoggedIn()) {
      loggedIn.value = true
      isTeacher.value = TokenManager.getRole() === 'teacher'
      userName.value = TokenManager.getName() || TokenManager.getUser() || ''
      if (!isTeacher.value) {
        currentPage.value = 'profile'
      }
    }

    // 全局 401 回调
    window.__onUnauthorized = () => {
      loggedIn.value = false
      isTeacher.value = false
      userName.value = ''
    }

    function navigate(page) {
      currentPage.value = page
    }

    function onLoginSuccess(data) {
      loggedIn.value = true
      isTeacher.value = data.role === 'teacher'
      userName.value = data.name || ''
      if (data.role === 'student') {
        currentPage.value = 'profile'
      } else {
        currentPage.value = 'dashboard'
      }
    }

    function onLogout() {
      loggedIn.value = false
      isTeacher.value = false
      userName.value = ''
      currentPage.value = 'dashboard'
    }

    return { sidebarOpen, currentPage, loggedIn, isTeacher, userName, theme, currentTheme: theme.current, navigate, onLoginSuccess, onLogout }
  },
}

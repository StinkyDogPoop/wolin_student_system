<script setup>
/**
 * Layout.vue — 主布局组件
 *
 * 包含：
 *   - TopNav    顶部导航栏（标题、主题切换、管理员头像）
 *   - Sidebar   侧边栏菜单
 *   - Main      内容展示区（按 currentPage 切换页面）
 *   - AgentChat 悬浮球 + 智能对话弹窗（全局固定定位）
 */
import { ref } from 'vue'
import { useTheme } from '../composables/useTheme.js'
import TopNav from './TopNav.vue'
import Sidebar from './Sidebar.vue'
import DashboardPage from './DashboardPage.vue'
import StudentPage from './StudentPage.vue'
import GradePage from './GradePage.vue'
import MailboxPage from './MailboxPage.vue'
import AgentChat from './AgentChat.vue'

// ---- 状态 ----
const sidebarOpen = ref(true)
const currentPage = ref('dashboard')
const theme = useTheme()

function navigate(page) {
  currentPage.value = page
}
</script>

<template>
  <div class="app-layout">
    <TopNav :theme="theme" @toggle-sidebar="sidebarOpen = !sidebarOpen" />
    <div class="app-body">
      <Sidebar :open="sidebarOpen" :current-page="currentPage" @navigate="navigate" />
      <main class="main-content" :class="{ expanded: !sidebarOpen }">
        <DashboardPage  v-if="currentPage === 'dashboard'" @navigate="navigate" />
        <StudentPage    v-if="currentPage === 'students'" />
        <GradePage      v-if="currentPage === 'grades'" />
        <MailboxPage    v-if="currentPage === 'mailbox'" />
      </main>
    </div>
    <AgentChat />
  </div>
</template>

<style scoped>
/* 整体布局样式与 index.html 中的定义一致 */
.app-layout { display: flex; flex-direction: column; min-height: 100vh; }
.app-body   { display: flex; flex: 1; margin-top: 56px; }
.main-content {
  flex: 1;
  margin-left: 220px;
  padding: 24px;
  transition: margin-left .25s ease;
  min-height: calc(100vh - 56px);
}
.main-content.expanded { margin-left: 60px; }

@media (max-width: 768px) {
  .main-content { margin-left: 0 !important; }
}
</style>

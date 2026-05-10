/**
 * useTheme.js — 多主题切换逻辑
 *
 * 支持的三种主题模式：
 *   - light  清爽白/灰配色（默认）
 *   - dark   深灰/黑配色，护眼科技风
 *   - pink   柔和粉/淡紫配色，温馨活泼
 *
 * 原理：通过 document.documentElement.className 切换主题类名，
 *       所有主题色值通过 CSS 自定义属性（--color-*）定义在对应类名下，
 *       因此切换主题=切换根元素 class，无需刷新组件。
 */

const THEME_KEY = 'wolin_theme'

const themes = ['light', 'dark', 'pink']

const themeLabels = {
  light: '亮色模式',
  dark: '黑色模式',
  pink: '粉色模式',
}

const themeIcons = {
  light: 'sun',
  dark: 'moon',
  pink: 'heart',
}

function getSavedTheme() {
  const saved = localStorage.getItem(THEME_KEY)
  return themes.includes(saved) ? saved : 'light'
}

function applyTheme(name) {
  // 先清除所有主题 class，再挂载当前主题
  document.documentElement.classList.remove(...themes)
  document.documentElement.classList.add(name)
  localStorage.setItem(THEME_KEY, name)
}

function useTheme() {
  // -------------------- 响应式状态 --------------------
  const current = Vue.ref(getSavedTheme())

  // 首次应用（确保 DOM 就绪后生效）
  applyTheme(current.value)

  // -------------------- 方法 --------------------
  function switchTo(name) {
    if (!themes.includes(name)) return
    current.value = name
    applyTheme(name)
  }

  function cycleNext() {
    const idx = themes.indexOf(current.value)
    const next = themes[(idx + 1) % themes.length]
    switchTo(next)
  }

  // -------------------- 返回 --------------------
  return {
    current,
    themes,
    themeLabels,
    themeIcons,
    switchTo,
    cycleNext,
  }
}

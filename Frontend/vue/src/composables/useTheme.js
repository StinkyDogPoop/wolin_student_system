/**
 * useTheme.js — 多主题切换 composable（Vite / Vue SFC 版本）
 *
 * 支持的三种主题模式：
 *   - light  清爽白/灰配色（默认）
 *   - dark   深灰/黑配色，护眼科技风
 *   - pink   柔和粉/淡紫配色，温馨活泼
 *
 * 原理：通过 document.documentElement.className 切换主题类名，
 *       所有主题色值通过 CSS 自定义属性定义，切换主题即切换根元素 class。
 */
import { ref } from 'vue'

const THEME_KEY = 'wolin_theme'

export const themes = ['light', 'dark', 'pink']

export const themeLabels = {
  light: '亮色模式',
  dark: '黑色模式',
  pink: '粉色模式',
}

function getSavedTheme() {
  const saved = localStorage.getItem(THEME_KEY)
  return themes.includes(saved) ? saved : 'light'
}

function applyTheme(name) {
  document.documentElement.classList.remove(...themes)
  document.documentElement.classList.add(name)
  localStorage.setItem(THEME_KEY, name)
}

export function useTheme() {
  const current = ref(getSavedTheme())
  applyTheme(current.value)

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

  return { current, switchTo, cycleNext }
}

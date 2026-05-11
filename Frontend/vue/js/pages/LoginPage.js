/**
 * LoginPage.js — 登录/注册页
 */

const LoginPage = {
  name: 'LoginPage',
  template: `
    <div class="login-wrapper">
      <div class="login-card">
        <div class="login-header">
          <span class="topnav-logo">W</span>
          <h2 class="login-title">沃林学生管理系统</h2>
          <p class="login-desc">登录以访问系统</p>
        </div>

        <!-- 登录/注册切换 Tab -->
        <div class="login-tabs">
          <button class="login-tab" :class="{ active: mode === 'login' }" @click="switchMode('login')">登录</button>
          <button class="login-tab" :class="{ active: mode === 'register' }" @click="switchMode('register')">注册</button>
        </div>

        <!-- 错误提示 -->
        <div class="login-error" v-if="error">{{ error }}</div>

        <!-- 登录表单 -->
        <form v-if="mode === 'login'" @submit.prevent="doLogin" class="login-form">
          <div class="form-field">
            <label>用户名</label>
            <input v-model="loginForm.username" type="text" class="form-input" placeholder="请输入用户名" required />
          </div>
          <div class="form-field">
            <label>密码</label>
            <input v-model="loginForm.password" type="password" class="form-input" placeholder="请输入密码" required />
          </div>
          <button type="submit" class="btn-primary login-btn" :disabled="loading">
            {{ loading ? '登录中...' : '登 录' }}
          </button>
        </form>

        <!-- 注册表单 -->
        <form v-if="mode === 'register'" @submit.prevent="doRegister" class="login-form">
          <div class="form-field">
            <label>用户名</label>
            <input v-model="regForm.username" type="text" class="form-input" placeholder="请输入用户名" required />
          </div>
          <div class="form-field">
            <label>密码</label>
            <input v-model="regForm.password" type="password" class="form-input" placeholder="请输入密码" required />
          </div>
          <div class="form-field">
            <label>确认密码</label>
            <input v-model="regForm.confirmPassword" type="password" class="form-input" placeholder="请再次输入密码" required />
          </div>
          <div class="form-field">
            <label>姓名</label>
            <input v-model="regForm.name" type="text" class="form-input" placeholder="请输入真实姓名" required />
          </div>
          <div class="form-field">
            <label>手机号</label>
            <input v-model="regForm.phone" type="text" class="form-input" placeholder="请输入手机号" required />
          </div>
          <div class="form-field">
            <label>学生ID <span class="field-hint">（选填）</span></label>
            <input v-model="regForm.stuId" type="number" class="form-input" placeholder="若已知学生ID可填写，留空则按姓名自动匹配" />
          </div>
          <div class="reg-hint">
            系统将根据姓名和手机号自动匹配教师表：若匹配成功则注册为<strong>教师</strong>角色；否则为<strong>学生</strong>角色，并按姓名自动关联学生记录。
          </div>
          <button type="submit" class="btn-primary login-btn" :disabled="loading">
            {{ loading ? '注册中...' : '注 册' }}
          </button>
        </form>
      </div>
    </div>
  `,

  emits: ['login-success'],

  data() {
    return {
      mode: 'login',
      error: '',
      loading: false,
      loginForm: { username: '', password: '' },
      regForm: { username: '', password: '', confirmPassword: '', name: '', phone: '', stuId: '' },
    }
  },

  methods: {
    switchMode(m) {
      this.mode = m
      this.error = ''
    },

    async doLogin() {
      this.error = ''
      this.loading = true
      try {
        const res = await AuthAPI.login(this.loginForm.username, this.loginForm.password)
        if (res.code === 200 && res.access_token) {
          const data = res.data || {}
          TokenManager.save(res.access_token, data.username || this.loginForm.username, data.role, data.name)
          this.$emit('login-success', { role: data.role, name: data.name })
        } else if (res.code === 423) {
          this.error = res.message || '账户已被锁定，请稍后重试'
        } else {
          this.error = res.message || '登录失败'
        }
      } catch (e) {
        this.error = e.message || '登录失败，请检查网络'
      } finally {
        this.loading = false
      }
    },

    async doRegister() {
      this.error = ''
      if (!this.regForm.name.trim() || !this.regForm.phone.trim()) {
        this.error = '姓名和手机号为必填项'
        return
      }
      if (this.regForm.password !== this.regForm.confirmPassword) {
        this.error = '两次密码不一致'
        return
      }
      this.loading = true
      try {
        const res = await AuthAPI.register(this.regForm.username, this.regForm.password, this.regForm.confirmPassword, this.regForm.name, this.regForm.phone, this.regForm.stuId)
        if (res.code === 200 || res.message === '注册成功') {
          // 注册成功后自动登录
          const loginRes = await AuthAPI.login(this.regForm.username, this.regForm.password)
          if (loginRes.code === 200 && loginRes.access_token) {
            const data = loginRes.data || {}
            TokenManager.save(loginRes.access_token, data.username || this.regForm.username, data.role, data.name)
            this.$emit('login-success', { role: data.role, name: data.name })
          }
        } else {
          this.error = res.message || '注册失败'
        }
      } catch (e) {
        this.error = e.message || '注册失败，请检查网络'
      } finally {
        this.loading = false
      }
    },
  },
}

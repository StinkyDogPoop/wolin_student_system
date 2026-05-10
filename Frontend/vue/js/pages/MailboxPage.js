/**
 * MailboxPage.js — 校长信箱页
 * 学生和教师均可访问
 */

const MailboxPage = {
  name: 'MailboxPage',
  template: `
    <div class="page page-mailbox">
      <div class="page-header">
        <h2 class="page-title">校长信箱</h2>
        <p class="page-desc">向校长提交建议、反馈或举报</p>
      </div>

      <div class="mailbox-grid">
        <!-- 写信表单 -->
        <div class="mailbox-form-card">
          <h3 class="dash-card-title">写一封信</h3>
          <form @submit.prevent="submitMail" class="mailbox-form">
            <div class="form-field">
              <label>主题</label>
              <input type="text" v-model="mail.subject" class="form-input" placeholder="请输入信件主题" required />
            </div>
            <div class="form-field">
              <label>类型</label>
              <select v-model="mail.type" class="form-input">
                <option value="建议">建议</option>
                <option value="反馈">反馈</option>
                <option value="举报">举报</option>
                <option value="其他">其他</option>
              </select>
            </div>
            <div class="form-field">
              <label>内容</label>
              <textarea v-model="mail.content" class="form-input form-textarea" rows="6" placeholder="请详细描述你的建议或反馈..." required></textarea>
            </div>
            <button type="submit" class="btn-primary" :disabled="sending">
              {{ sending ? '发送中...' : '发送信件' }}
            </button>
            <div v-if="successMsg" style="color:var(--c-stat-green);font-size:13px;margin-top:8px">{{ successMsg }}</div>
            <div v-if="errorMsg" style="color:#ef4444;font-size:13px;margin-top:8px">{{ errorMsg }}</div>
          </form>
        </div>

        <!-- 已发送的信件列表 -->
        <div class="mailbox-list-card">
          <h3 class="dash-card-title">已发送的信件</h3>
          <div class="mail-list">
            <div class="mail-item" v-for="m in sentMails" :key="m.id">
              <div class="mail-item-header">
                <span class="mail-type-badge" :class="'badge-' + m.type">{{ m.type }}</span>
                <span class="mail-item-subject">{{ m.subject }}</span>
                <span class="mail-item-time">{{ m.time }}</span>
              </div>
              <p class="mail-item-preview">{{ m.content.slice(0, 60) }}{{ m.content.length > 60 ? '...' : '' }}</p>
              <span class="mail-status" :class="m.replied ? 'replied' : 'pending'">
                {{ m.replied ? '已回复' : '待回复' }}
              </span>
            </div>
            <p v-if="sentMails.length === 0" class="empty-hint">暂无已发送的信件，快去写一封吧！</p>
          </div>
        </div>
      </div>
    </div>
  `,

  data() {
    return {
      mail: { subject: '', type: '建议', content: '' },
      sending: false,
      successMsg: '',
      errorMsg: '',
      sentMails: [
        { id: 1, type: '建议', subject: '关于增加自习室的建议', content: '建议学校在图书馆增设自习室，满足更多学生的学习需求。', time: '2026-05-08', replied: true },
        { id: 2, type: '反馈', subject: '食堂卫生问题反馈', content: '近期食堂三楼部分窗口存在卫生不达标的情况，希望能够改善。', time: '2026-05-07', replied: false },
      ],
    }
  },

  methods: {
    submitMail() {
      if (this.sending) return
      this.successMsg = ''
      this.errorMsg = ''
      this.sending = true

      // 模拟提交（校长信箱通过林黛玉 Agent 内部处理）
      setTimeout(() => {
        this.sentMails.unshift({
          id: Date.now(),
          type: this.mail.type,
          subject: this.mail.subject,
          content: this.mail.content,
          time: new Date().toISOString().slice(0, 10),
          replied: false,
        })
        this.mail = { subject: '', type: '建议', content: '' }
        this.sending = false
        this.successMsg = '信件已成功发送！'
      }, 800)
    },
  },
}

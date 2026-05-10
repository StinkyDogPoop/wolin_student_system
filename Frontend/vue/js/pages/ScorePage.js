/**
 * ScorePage.js — 成绩管理页（教师端）
 * CRUD: 录入 / 修改 / 删除成绩
 */

const ScorePage = {
  name: 'ScorePage',
  template: `
    <div class="page page-scores">
      <div class="page-header">
        <h2 class="page-title">成绩管理</h2>
        <p class="page-desc">录入、修改和删除学生成绩</p>
      </div>

      <!-- 操作栏 -->
      <div class="search-bar">
        <input v-model="searchStuId" placeholder="输入学号查询成绩" type="number" class="search-input" />
        <button class="btn-primary" @click="loadScores">查询</button>
        <button class="btn-primary" @click="openAdd" style="margin-left:auto">+ 录入成绩</button>
      </div>

      <!-- 成绩表格 -->
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>学号</th><th>姓名</th><th>考试次序</th><th>成绩</th><th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(s, idx) in scores" :key="idx">
              <td>{{ s.stu_id || '-' }}</td>
              <td>{{ s.name || s.stu_id || '-' }}</td>
              <td>第 {{ s.exam_order }} 次</td>
              <td :class="scoreClass(s.score)">{{ s.score }}</td>
              <td>
                <div class="action-btns">
                  <button class="action-btn edit" @click="openEdit(s)">编辑</button>
                  <button class="action-btn delete" @click="doDelete(s)">删除</button>
                </div>
              </td>
            </tr>
            <tr v-if="scores.length === 0 && !loading">
              <td colspan="5" class="empty-cell">请输入学号查询成绩</td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- 添加/编辑模态框 -->
      <div class="modal-overlay" v-if="showModal" @click.self="showModal = false">
        <div class="modal-dialog">
          <h3 class="dash-card-title">{{ editing ? '编辑成绩' : '录入成绩' }}</h3>
          <form @submit.prevent="doSave" class="modal-form">
            <div class="form-field">
              <label>学号 <span style="color:red">*</span></label>
              <input v-model="form.stu_id" type="number" class="form-input" :disabled="editing" required />
            </div>
            <div class="form-field">
              <label>考试次序 <span style="color:red">*</span></label>
              <input v-model="form.exam_order" type="number" class="form-input" :disabled="editing" required />
            </div>
            <div class="form-field">
              <label>成绩 <span style="color:red">*</span></label>
              <input v-model="form.score" type="number" step="0.1" class="form-input" required />
            </div>
            <div class="modal-actions">
              <button type="button" class="btn-outline" @click="showModal = false">取消</button>
              <button type="submit" class="btn-primary" :disabled="saving">{{ saving ? '保存中...' : '保存' }}</button>
            </div>
          </form>
        </div>
      </div>
    </div>
  `,

  data() {
    return {
      loading: false,
      searchStuId: '',
      scores: [],

      showModal: false,
      editing: false,
      saving: false,
      form: { stu_id: '', exam_order: '', score: '' },
    }
  },

  methods: {
    async loadScores() {
      if (!this.searchStuId) return
      this.loading = true
      try {
        const res = await ScoreAPI.getByStudentId(this.searchStuId)
        if (res.code === 200 && res.data) {
          this.scores = Array.isArray(res.data) ? res.data : [res.data]
        } else {
          this.scores = []
        }
      } catch (e) {
        console.error(e)
        this.scores = []
      } finally {
        this.loading = false
      }
    },

    scoreClass(s) {
      if (s == null) return ''
      if (s >= 90) return 'score-excellent'
      if (s >= 70) return 'score-good'
      if (s >= 60) return 'score-pass'
      return 'score-fail'
    },

    openAdd() {
      this.editing = false
      this.form = { stu_id: '', exam_order: '', score: '' }
      this.showModal = true
    },

    openEdit(s) {
      this.editing = true
      this.form = {
        stu_id: String(s.stu_id || ''),
        exam_order: String(s.exam_order || ''),
        score: String(s.score || ''),
      }
      this.showModal = true
    },

    async doSave() {
      this.saving = true
      try {
        const data = {
          stu_id: parseInt(this.form.stu_id),
          exam_order: parseInt(this.form.exam_order),
          score: parseFloat(this.form.score),
        }
        if (this.editing) {
          await ScoreAPI.update(data)
        } else {
          await ScoreAPI.add(data)
        }
        this.showModal = false
        if (this.searchStuId === String(data.stu_id)) {
          this.loadScores()
        }
      } catch (e) {
        alert(e.message)
      } finally {
        this.saving = false
      }
    },

    async doDelete(s) {
      if (!confirm('确定删除该成绩记录吗？')) return
      try {
        await ScoreAPI.delete(s.stu_id, s.exam_order)
        this.loadScores()
      } catch (e) {
        alert(e.message)
      }
    },
  },
}

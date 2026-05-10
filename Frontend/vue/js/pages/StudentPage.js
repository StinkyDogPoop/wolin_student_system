/**
 * StudentPage.js — 学生管理页（教师端）
 * CRUD: 查询 / 添加 / 修改 / 删除 / 批量操作
 */

const StudentPage = {
  name: 'StudentPage',
  template: `
    <div class="page page-students">
      <div class="page-header">
        <h2 class="page-title">学生管理</h2>
        <p class="page-desc">查询、添加、修改和删除学生信息</p>
      </div>

      <!-- 搜索栏 -->
      <div class="search-bar">
        <input v-model="filters.name" placeholder="姓名" class="search-input" />
        <input v-model="filters.class_id" placeholder="班级ID" class="search-input" />
        <input v-model="filters.major" placeholder="专业" class="search-input" />
        <input v-model="filters.origin" placeholder="生源地" class="search-input" />
        <input v-model="filters.education" placeholder="学历" class="search-input" />
        <select v-model="filters.gender" class="search-input">
          <option value="">性别</option>
          <option value="男">男</option>
          <option value="女">女</option>
        </select>
        <button class="btn-primary" @click="doSearch">搜索</button>
        <button class="btn-outline" @click="resetFilters">重置</button>
        <button class="btn-primary" @click="openAdd" style="margin-left:auto">
          + 添加学生
        </button>
      </div>

      <!-- 批量操作栏 -->
      <div class="search-bar" v-if="selectedIds.length > 0">
        <span style="font-size:13px;color:var(--c-text-secondary)">已选 {{ selectedIds.length }} 项</span>
        <button class="btn-outline" @click="showBatchClass = true">批量分配班级</button>
        <button class="btn-outline" style="color:#dc2626;border-color:#dc2626" @click="doBatchDelete">批量删除</button>
        <button class="btn-outline" @click="selectedIds = []">取消选择</button>
      </div>

      <!-- 表格 -->
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th style="width:40px">
                <input type="checkbox" :checked="allSelected" @change="toggleAll" style="cursor:pointer" />
              </th>
              <th>学号</th><th>姓名</th><th>性别</th><th>年龄</th>
              <th>班级ID</th><th>专业</th><th>学历</th>
              <th>生源地</th><th>毕业学校</th><th>导师ID</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="s in students" :key="s.stu_id" :class="{ 'row-selected': selectedIds.includes(s.stu_id) }">
              <td>
                <input type="checkbox" :checked="selectedIds.includes(s.stu_id)" @change="toggleSelect(s.stu_id)" style="cursor:pointer" />
              </td>
              <td>{{ s.stu_id }}</td>
              <td>{{ s.name }}</td>
              <td>{{ s.gender || '-' }}</td>
              <td>{{ s.age || '-' }}</td>
              <td>{{ s.class_id || '-' }}</td>
              <td>{{ s.major || '-' }}</td>
              <td>{{ s.education || '-' }}</td>
              <td>{{ s.origin || '-' }}</td>
              <td>{{ s.graduate_school || '-' }}</td>
              <td>{{ s.advisor_id || '-' }}</td>
              <td>
                <div class="action-btns">
                  <button class="action-btn edit" @click="openEdit(s)">编辑</button>
                  <button class="action-btn delete" @click="doDelete(s)">删除</button>
                </div>
              </td>
            </tr>
            <tr v-if="students.length === 0 && !loading">
              <td colspan="12" class="empty-cell">暂无数据</td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- 分页 -->
      <div class="pagination" v-if="totalPages > 1">
        <button :disabled="page <= 1" @click="page--">上一页</button>
        <button v-for="p in visiblePages" :key="p" :class="{ active: p === page }" @click="page = p">{{ p }}</button>
        <button :disabled="page >= totalPages" @click="page++">下一页</button>
        <span class="page-info">第 {{ page }} / {{ totalPages }} 页</span>
      </div>

      <!-- 添加/编辑模态框 -->
      <div class="modal-overlay" v-if="showModal" @click.self="showModal = false">
        <div class="modal-dialog">
          <h3 class="dash-card-title">{{ editing ? '编辑学生' : '添加学生' }}</h3>
          <form @submit.prevent="doSave" class="modal-form">
            <div class="form-field">
              <label>姓名 <span style="color:red">*</span></label>
              <input v-model="form.name" class="form-input" required />
            </div>
            <div class="form-field">
              <label>班级ID <span style="color:red">*</span></label>
              <input v-model="form.class_id" type="number" class="form-input" required />
            </div>
            <div class="form-field">
              <label>导师ID <span style="color:red">*</span></label>
              <input v-model="form.advisor_id" type="number" class="form-input" required />
            </div>
            <div class="form-field">
              <label>性别</label>
              <select v-model="form.gender" class="form-input">
                <option value="">不限</option>
                <option value="男">男</option>
                <option value="女">女</option>
              </select>
            </div>
            <div class="form-field">
              <label>年龄</label>
              <input v-model="form.age" type="number" class="form-input" />
            </div>
            <div class="form-field">
              <label>专业</label>
              <input v-model="form.major" class="form-input" />
            </div>
            <div class="form-field">
              <label>学历</label>
              <input v-model="form.education" class="form-input" />
            </div>
            <div class="form-field">
              <label>生源地</label>
              <input v-model="form.origin" class="form-input" />
            </div>
            <div class="form-field">
              <label>毕业学校</label>
              <input v-model="form.graduate_school" class="form-input" />
            </div>
            <div class="form-field">
              <label>入学时间 (YYYY-MM-DD)</label>
              <input v-model="form.enroll_time" class="form-input" />
            </div>
            <div class="form-field">
              <label>毕业时间 (YYYY-MM-DD)</label>
              <input v-model="form.graduate_time" class="form-input" />
            </div>
            <div class="modal-actions">
              <button type="button" class="btn-outline" @click="showModal = false">取消</button>
              <button type="submit" class="btn-primary" :disabled="saving">{{ saving ? '保存中...' : '保存' }}</button>
            </div>
          </form>
        </div>
      </div>

      <!-- 批量分配班级模态框 -->
      <div class="modal-overlay" v-if="showBatchClass" @click.self="showBatchClass = false">
        <div class="modal-dialog">
          <h3 class="dash-card-title">批量分配班级</h3>
          <p style="font-size:13px;color:var(--c-text-secondary);margin-bottom:12px">
            将 {{ selectedIds.length }} 名学生分配到目标班级
          </p>
          <form @submit.prevent="doBatchAssignClass" class="modal-form">
            <div class="form-field">
              <label>目标班级ID <span style="color:red">*</span></label>
              <input v-model="batchClassId" type="number" class="form-input" required placeholder="输入班级ID" />
            </div>
            <div class="modal-actions">
              <button type="button" class="btn-outline" @click="showBatchClass = false">取消</button>
              <button type="submit" class="btn-primary" :disabled="saving">{{ saving ? '分配中...' : '确认分配' }}</button>
            </div>
          </form>
        </div>
      </div>
    </div>
  `,

  data() {
    return {
      loading: false,
      students: [],
      page: 1,
      pageSize: 10,
      totalPages: 1,
      filters: { name: '', class_id: '', major: '', origin: '', education: '', gender: '' },

      showModal: false,
      editing: false,
      saving: false,
      form: { stu_id: null, name: '', class_id: '', advisor_id: '', gender: '', age: '', major: '', education: '', origin: '', graduate_school: '', enroll_time: '', graduate_time: '' },

      selectedIds: [],
      showBatchClass: false,
      batchClassId: '',
    }
  },

  mounted() {
    this.doSearch()
  },

  computed: {
    visiblePages() {
      const total = this.totalPages
      const current = this.page
      if (total <= 7) return Array.from({ length: total }, (_, i) => i + 1)
      const start = Math.max(1, current - 3)
      const end = Math.min(total, start + 6)
      return Array.from({ length: end - start + 1 }, (_, i) => start + i)
    },
    allSelected() {
      return this.students.length > 0 && this.students.every(s => this.selectedIds.includes(s.stu_id))
    },
  },

  methods: {
    async doSearch() {
      this.loading = true
      this.page = 1
      this.selectedIds = []
      try {
        const params = { ...this.filters, page: this.page, limit: this.pageSize }
        const res = await StudentAPI.query(params)
        if (res.code === 200) {
          this.students = res.data || []
          this.totalPages = Math.ceil((res.total || this.students.length) / this.pageSize) || 1
        }
      } catch (e) {
        console.error(e)
      } finally {
        this.loading = false
      }
    },

    resetFilters() {
      this.filters = { name: '', class_id: '', major: '', origin: '', education: '', gender: '' }
      this.doSearch()
    },

    toggleSelect(stuId) {
      const idx = this.selectedIds.indexOf(stuId)
      if (idx >= 0) this.selectedIds.splice(idx, 1)
      else this.selectedIds.push(stuId)
    },

    toggleAll() {
      if (this.allSelected) {
        this.selectedIds = []
      } else {
        this.selectedIds = this.students.map(s => s.stu_id)
      }
    },

    openAdd() {
      this.editing = false
      this.form = { stu_id: null, name: '', class_id: '', advisor_id: '', gender: '', age: '', major: '', education: '', origin: '', graduate_school: '', enroll_time: '', graduate_time: '' }
      this.showModal = true
    },

    openEdit(s) {
      this.editing = true
      this.form = {
        stu_id: s.stu_id,
        name: s.name || '',
        class_id: s.class_id != null ? String(s.class_id) : '',
        advisor_id: s.advisor_id != null ? String(s.advisor_id) : '',
        gender: s.gender || '',
        age: s.age != null ? String(s.age) : '',
        major: s.major || '',
        education: s.education || '',
        origin: s.origin || '',
        graduate_school: s.graduate_school || '',
        enroll_time: s.enroll_time || '',
        graduate_time: s.graduate_time || '',
      }
      this.showModal = true
    },

    async doSave() {
      this.saving = true
      try {
        const data = { ...this.form }
        if (this.editing) {
          await StudentAPI.update(data)
        } else {
          await StudentAPI.add(data)
        }
        this.showModal = false
        this.doSearch()
      } catch (e) {
        alert(e.message)
      } finally {
        this.saving = false
      }
    },

    async doDelete(s) {
      if (!confirm('确定删除学生 ' + s.name + ' 吗？')) return
      try {
        await StudentAPI.delete(s.stu_id)
        this.doSearch()
      } catch (e) {
        alert(e.message)
      }
    },

    async doBatchDelete() {
      if (!confirm('确定删除已选的 ' + this.selectedIds.length + ' 名学生吗？此操作不可撤销。')) return
      this.saving = true
      try {
        await StudentAPI.batchDelete(this.selectedIds)
        this.selectedIds = []
        this.doSearch()
      } catch (e) {
        alert(e.message)
      } finally {
        this.saving = false
      }
    },

    async doBatchAssignClass() {
      if (!this.batchClassId) return
      this.saving = true
      try {
        await StudentAPI.batchAssignClass(this.selectedIds, parseInt(this.batchClassId))
        this.showBatchClass = false
        this.batchClassId = ''
        this.selectedIds = []
        this.doSearch()
      } catch (e) {
        alert(e.message)
      } finally {
        this.saving = false
      }
    },
  },

  watch: {
    page() {
      this.doSearch()
    },
  },
}

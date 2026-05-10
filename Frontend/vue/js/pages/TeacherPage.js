/**
 * TeacherPage.js — 教师管理页（教师端）
 * CRUD: 查询 / 添加 / 修改 / 删除
 */

const TeacherPage = {
  name: 'TeacherPage',
  template: `
    <div class="page page-teachers">
      <div class="page-header">
        <h2 class="page-title">教师管理</h2>
        <p class="page-desc">查询、添加、修改和删除教师信息</p>
      </div>

      <!-- 搜索栏 -->
      <div class="search-bar">
        <input v-model="filters.name_search" placeholder="姓名" class="search-input" />
        <input v-model="filters.phone_search" placeholder="手机号" class="search-input" />
        <select v-model="filters.gender_search" class="search-input">
          <option value="">性别</option>
          <option value="男">男</option>
          <option value="女">女</option>
        </select>
        <select v-model="filters.position_search" class="search-input">
          <option value="">职位</option>
          <option value="班主任">班主任</option>
          <option value="授课老师">授课老师</option>
          <option value="咨询顾问">咨询顾问</option>
        </select>
        <button class="btn-primary" @click="doSearch">搜索</button>
        <button class="btn-outline" @click="resetFilters">重置</button>
        <button class="btn-primary" @click="openAdd" style="margin-left:auto">
          + 添加教师
        </button>
      </div>

      <!-- 表格 -->
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>教师ID</th><th>姓名</th><th>性别</th><th>手机号</th><th>职位</th><th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="t in teachers" :key="t.teacher_id">
              <td>{{ t.teacher_id }}</td>
              <td>{{ t.name }}</td>
              <td>{{ t.gender || '-' }}</td>
              <td>{{ t.phone || '-' }}</td>
              <td>{{ t.position || '-' }}</td>
              <td>
                <div class="action-btns">
                  <button class="action-btn edit" @click="openEdit(t)">编辑</button>
                  <button class="action-btn delete" @click="doDelete(t)">删除</button>
                </div>
              </td>
            </tr>
            <tr v-if="teachers.length === 0 && !loading">
              <td colspan="6" class="empty-cell">暂无数据</td>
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
          <h3 class="dash-card-title">{{ editing ? '编辑教师' : '添加教师' }}</h3>
          <form @submit.prevent="doSave" class="modal-form">
            <div class="form-field">
              <label>姓名 <span style="color:red">*</span></label>
              <input v-model="form.name" class="form-input" maxlength="20" required />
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
              <label>手机号</label>
              <input v-model="form.phone" class="form-input" placeholder="1 开头 11 位" />
            </div>
            <div class="form-field">
              <label>职位</label>
              <select v-model="form.position" class="form-input">
                <option value="">不限</option>
                <option value="班主任">班主任</option>
                <option value="授课老师">授课老师</option>
                <option value="咨询顾问">咨询顾问</option>
              </select>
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
      teachers: [],
      page: 1,
      pageSize: 10,
      totalPages: 1,
      filters: { name_search: '', phone_search: '', gender_search: '', position_search: '' },

      showModal: false,
      editing: false,
      saving: false,
      form: { name: '', gender: '', phone: '', position: '' },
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
  },

  methods: {
    async doSearch() {
      this.loading = true
      try {
        const params = { ...this.filters, page: this.page, size: this.pageSize }
        const res = await TeacherAPI.query(params)
        if (res.code === 200) {
          this.teachers = res.data || []
          this.totalPages = Math.ceil((res.total || this.teachers.length) / this.pageSize) || 1
        }
      } catch (e) {
        console.error(e)
      } finally {
        this.loading = false
      }
    },

    resetFilters() {
      this.filters = { name_search: '', phone_search: '', gender_search: '', position_search: '' }
      this.doSearch()
    },

    openAdd() {
      this.editing = false
      this.form = { name: '', gender: '', phone: '', position: '' }
      this.showModal = true
    },

    openEdit(t) {
      this.editing = true
      this.editId = t.teacher_id
      this.form = {
        name: t.name || '',
        gender: t.gender || '',
        phone: t.phone || '',
        position: t.position || '',
      }
      this.showModal = true
    },

    async doSave() {
      this.saving = true
      try {
        if (this.editing) {
          await TeacherAPI.update(this.editId, this.form)
        } else {
          await TeacherAPI.add(this.form)
        }
        this.showModal = false
        this.doSearch()
      } catch (e) {
        alert(e.message)
      } finally {
        this.saving = false
      }
    },

    async doDelete(t) {
      if (!confirm('确定删除教师 ' + t.name + ' 吗？')) return
      try {
        await TeacherAPI.delete(t.teacher_id)
        this.doSearch()
      } catch (e) {
        alert(e.message)
      }
    },
  },
}

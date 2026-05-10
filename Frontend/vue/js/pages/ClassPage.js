/**
 * ClassPage.js — 班级管理页（教师端）
 * CRUD: 查询 / 添加 / 修改 / 删除
 */

const ClassPage = {
  name: 'ClassPage',
  template: `
    <div class="page page-classes">
      <div class="page-header">
        <h2 class="page-title">班级管理</h2>
        <p class="page-desc">查询、添加、修改和删除班级信息</p>
      </div>

      <!-- 搜索栏 -->
      <div class="search-bar">
        <input v-model="filters.class_name" placeholder="班级名称" class="search-input" />
        <input v-model="filters.head_teacher_id" placeholder="班主任ID" type="number" class="search-input" />
        <input v-model="filters.teacher_id" placeholder="授课老师ID" type="number" class="search-input" />
        <input v-model="filters.start_time" placeholder="开班时间 (YYYY-MM-DD)" class="search-input" />
        <button class="btn-primary" @click="doSearch">搜索</button>
        <button class="btn-outline" @click="resetFilters">重置</button>
        <button class="btn-primary" @click="openAdd" style="margin-left:auto">
          + 添加班级
        </button>
      </div>

      <!-- 表格 -->
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>班级ID</th><th>班级名称</th><th>班主任</th><th>授课老师</th><th>开班时间</th><th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="c in classes" :key="c.class_id">
              <td>{{ c.class_id }}</td>
              <td>{{ c.class_name || '-' }}</td>
              <td>{{ c.head_teacher_name || c.head_teacher_id || '-' }}</td>
              <td>{{ c.teacher_name || c.teacher_id || '-' }}</td>
              <td>{{ c.start_time || '-' }}</td>
              <td>
                <div class="action-btns">
                  <button class="action-btn edit" @click="openEdit(c)">编辑</button>
                  <button class="action-btn delete" @click="doDelete(c)">删除</button>
                </div>
              </td>
            </tr>
            <tr v-if="classes.length === 0 && !loading">
              <td colspan="6" class="empty-cell">暂无数据</td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- 分页 -->
      <div class="pagination" v-if="totalPages > 1">
        <button :disabled="page <= 0" @click="page--">上一页</button>
        <button v-for="p in visiblePages" :key="p" :class="{ active: p === page }" @click="page = p">{{ p }}</button>
        <button :disabled="classes.length < pageSize" @click="page++">下一页</button>
        <span class="page-info">第 {{ page + 1 }} 页</span>
      </div>

      <!-- 添加/编辑模态框 -->
      <div class="modal-overlay" v-if="showModal" @click.self="showModal = false">
        <div class="modal-dialog">
          <h3 class="dash-card-title">{{ editing ? '编辑班级' : '添加班级' }}</h3>
          <form @submit.prevent="doSave" class="modal-form">
            <div class="form-field">
              <label>班级名称 <span style="color:red">*</span></label>
              <input v-model="form.class_name" class="form-input" required />
            </div>
            <div class="form-field">
              <label>班主任ID</label>
              <input v-model="form.head_teacher_id" type="number" class="form-input" placeholder="班主任必须具有 班主任 职位" />
            </div>
            <div class="form-field">
              <label>授课老师ID</label>
              <input v-model="form.teacher_id" type="number" class="form-input" placeholder="授课老师必须具有 授课老师 职位" />
            </div>
            <div class="form-field">
              <label>开班时间</label>
              <input v-model="form.start_time" class="form-input" placeholder="YYYY-MM-DD" />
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
      classes: [],
      page: 0,
      pageSize: 10,
      totalPages: 1,
      filters: { class_name: '', head_teacher_id: '', teacher_id: '', start_time: '' },

      showModal: false,
      editing: false,
      saving: false,
      form: { class_name: '', head_teacher_id: '', teacher_id: '', start_time: '' },
    }
  },

  mounted() {
    this.doSearch()
  },

  computed: {
    visiblePages() {
      const total = this.totalPages
      const current = this.page
      if (total <= 7) return Array.from({ length: total }, (_, i) => i)
      const start = Math.max(0, current - 3)
      const end = Math.min(total - 1, start + 6)
      return Array.from({ length: end - start + 1 }, (_, i) => start + i)
    },
  },

  methods: {
    async doSearch() {
      this.loading = true
      try {
        const params = { skip: this.page * this.pageSize, limit: this.pageSize }
        if (this.filters.class_name) params.class_name = this.filters.class_name
        if (this.filters.head_teacher_id) params.head_teacher_id = this.filters.head_teacher_id
        if (this.filters.teacher_id) params.teacher_id = this.filters.teacher_id
        if (this.filters.start_time) params.start_time = this.filters.start_time
        const res = await ClassAPI.query(params)
        if (res.code === 200) {
          this.classes = res.data || []
          this.totalPages = Math.ceil((res.total || this.classes.length) / this.pageSize) || 1
        }
      } catch (e) {
        console.error(e)
      } finally {
        this.loading = false
      }
    },

    resetFilters() {
      this.filters = { class_name: '', head_teacher_id: '', teacher_id: '', start_time: '' }
      this.doSearch()
    },

    openAdd() {
      this.editing = false
      this.form = { class_name: '', head_teacher_id: '', teacher_id: '', start_time: '' }
      this.showModal = true
    },

    openEdit(c) {
      this.editing = true
      this.editId = c.class_id
      this.form = {
        class_name: c.class_name || '',
        head_teacher_id: c.head_teacher_id != null ? String(c.head_teacher_id) : '',
        teacher_id: c.teacher_id != null ? String(c.teacher_id) : '',
        start_time: c.start_time || '',
      }
      this.showModal = true
    },

    async doSave() {
      this.saving = true
      try {
        if (this.editing) {
          await ClassAPI.update(this.editId, this.form)
        } else {
          await ClassAPI.add(this.form)
        }
        this.showModal = false
        this.doSearch()
      } catch (e) {
        alert(e.message)
      } finally {
        this.saving = false
      }
    },

    async doDelete(c) {
      if (!confirm('确定删除班级 ' + (c.class_name || c.class_id) + ' 吗？')) return
      try {
        await ClassAPI.delete(c.class_id)
        this.doSearch()
      } catch (e) {
        alert(e.message)
      }
    },
  },
}

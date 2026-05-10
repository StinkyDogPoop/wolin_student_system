/**
 * EmploymentPage.js — 就业管理页（教师端）
 * CRUD: 查询 / 添加 / 修改 / 删除 / 恢复
 */

const EmploymentPage = {
  name: 'EmploymentPage',
  template: `
    <div class="page page-employment">
      <div class="page-header">
        <h2 class="page-title">就业管理</h2>
        <p class="page-desc">查询、添加、修改和删除学生就业信息</p>
      </div>

      <!-- 搜索栏 -->
      <div class="search-bar">
        <input v-model="filters.stu_id" placeholder="学号" type="number" class="search-input" />
        <input v-model="filters.name" placeholder="学生姓名" class="search-input" />
        <input v-model="filters.company" placeholder="公司" class="search-input" />
        <input v-model="filters.class_id" placeholder="班级ID" type="number" class="search-input" />
        <button class="btn-primary" @click="doSearch">搜索</button>
        <button class="btn-outline" @click="resetFilters">重置</button>
        <button class="btn-primary" @click="openAdd" style="margin-left:auto">+ 添加就业</button>
      </div>

      <!-- 表格 -->
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>学号</th><th>姓名</th><th>公司</th><th>薪资</th><th>职位</th><th>班级</th><th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="e in list" :key="e.stu_id">
              <td>{{ e.stu_id }}</td>
              <td>{{ e.stu_name || e.stu_id || '-' }}</td>
              <td>{{ e.company || '-' }}</td>
              <td>{{ e.salary != null ? '¥' + e.salary : '-' }}</td>
              <td>{{ e.position || '-' }}</td>
              <td>{{ e.class_name || e.class_id || '-' }}</td>
              <td>
                <div class="action-btns">
                  <button class="action-btn edit" @click="openEdit(e)">编辑</button>
                  <button class="action-btn delete" @click="doDelete(e)">删除</button>
                </div>
              </td>
            </tr>
            <tr v-if="list.length === 0 && !loading">
              <td colspan="7" class="empty-cell">暂无数据</td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- 添加/编辑模态框 -->
      <div class="modal-overlay" v-if="showModal" @click.self="showModal = false">
        <div class="modal-dialog">
          <h3 class="dash-card-title">{{ editing ? '编辑就业信息' : '添加就业信息' }}</h3>
          <form @submit.prevent="doSave" class="modal-form">
            <div class="form-field">
              <label>学号 <span style="color:red">*</span></label>
              <input v-model="form.stu_id" type="number" class="form-input" :disabled="editing" required />
            </div>
            <div class="form-field">
              <label>公司</label>
              <input v-model="form.company" class="form-input" />
            </div>
            <div class="form-field">
              <label>薪资</label>
              <input v-model="form.salary" type="number" step="0.01" class="form-input" />
            </div>
            <div class="form-field">
              <label>职位</label>
              <input v-model="form.position" class="form-input" />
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
      list: [],
      filters: { stu_id: '', name: '', company: '', class_id: '' },

      showModal: false,
      editing: false,
      saving: false,
      form: { stu_id: '', company: '', salary: '', position: '' },
    }
  },

  mounted() {
    this.doSearch()
  },

  methods: {
    async doSearch() {
      this.loading = true
      try {
        const params = {}
        if (this.filters.stu_id) params.stu_id = this.filters.stu_id
        if (this.filters.name) params.name = this.filters.name
        if (this.filters.company) params.company = this.filters.company
        if (this.filters.class_id) params.class_id = this.filters.class_id
        const res = await EmploymentAPI.query(params)
        if (res.code === 200) {
          this.list = Array.isArray(res.data) ? res.data : (res.data ? [res.data] : [])
        }
      } catch (e) {
        console.error(e)
      } finally {
        this.loading = false
      }
    },

    resetFilters() {
      this.filters = { stu_id: '', name: '', company: '', class_id: '' }
      this.doSearch()
    },

    openAdd() {
      this.editing = false
      this.form = { stu_id: '', company: '', salary: '', position: '' }
      this.showModal = true
    },

    openEdit(e) {
      this.editing = true
      this.form = {
        stu_id: String(e.stu_id || ''),
        company: e.company || '',
        salary: e.salary != null ? String(e.salary) : '',
        position: e.position || '',
      }
      this.showModal = true
    },

    async doSave() {
      this.saving = true
      try {
        const data = {
          stu_id: parseInt(this.form.stu_id),
          company: this.form.company,
          salary: this.form.salary ? parseFloat(this.form.salary) : null,
          position: this.form.position,
        }
        if (this.editing) {
          await EmploymentAPI.update(data)
        } else {
          await EmploymentAPI.add(data)
        }
        this.showModal = false
        this.doSearch()
      } catch (e) {
        alert(e.message)
      } finally {
        this.saving = false
      }
    },

    async doDelete(e) {
      if (!confirm('确定删除该学生的就业信息吗？')) return
      try {
        await EmploymentAPI.delete(e.stu_id)
        this.doSearch()
      } catch (e2) {
        alert(e2.message)
      }
    },
  },
}

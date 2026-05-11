/**
 * StudentProfilePage.js — 学生个人信息页
 * 包含：本人学生信息、本人成绩、本人就业信息
 */

const StudentProfilePage = {
  name: 'StudentProfilePage',
  template: `
    <div class="page page-profile">
      <div class="page-header">
        <h2 class="page-title">我的信息</h2>
        <p class="page-desc">查看个人学生信息、成绩和就业情况</p>
      </div>

      <!-- 加载态 -->
      <div v-if="loading" class="empty-hint">加载中...</div>

      <!-- 错误态 -->
      <div v-else-if="error" class="empty-hint" style="color:#ef4444">{{ error }}</div>

      <template v-else>
        <!-- ===== 学生基本信息卡片 ===== -->
        <div class="profile-section" v-if="studentInfo">
          <h3 class="dash-card-title">基本信息</h3>
          <div class="profile-info-grid">
            <div class="profile-info-item">
              <span class="profile-label">姓名</span>
              <span class="profile-value">{{ studentInfo.name || '-' }}</span>
            </div>
            <div class="profile-info-item">
              <span class="profile-label">学号</span>
              <span class="profile-value">{{ studentInfo.stu_id || '-' }}</span>
            </div>
            <div class="profile-info-item">
              <span class="profile-label">性别</span>
              <span class="profile-value">{{ studentInfo.gender || '-' }}</span>
            </div>
            <div class="profile-info-item">
              <span class="profile-label">年龄</span>
              <span class="profile-value">{{ studentInfo.age || '-' }}</span>
            </div>
            <div class="profile-info-item">
              <span class="profile-label">班级</span>
              <span class="profile-value">{{ studentInfo.class_name || studentInfo.class_id || '-' }}</span>
            </div>
            <div class="profile-info-item">
              <span class="profile-label">专业</span>
              <span class="profile-value">{{ studentInfo.major || '-' }}</span>
            </div>
            <div class="profile-info-item">
              <span class="profile-label">学历</span>
              <span class="profile-value">{{ studentInfo.education || '-' }}</span>
            </div>
            <div class="profile-info-item">
              <span class="profile-label">生源地</span>
              <span class="profile-value">{{ studentInfo.origin || '-' }}</span>
            </div>
            <div class="profile-info-item">
              <span class="profile-label">毕业学校</span>
              <span class="profile-value">{{ studentInfo.graduate_school || '-' }}</span>
            </div>
            <div class="profile-info-item">
              <span class="profile-label">入学时间</span>
              <span class="profile-value">{{ studentInfo.enroll_time || '-' }}</span>
            </div>
            <div class="profile-info-item">
              <span class="profile-label">毕业时间</span>
              <span class="profile-value">{{ studentInfo.graduate_time || '-' }}</span>
            </div>
          </div>
        </div>

        <!-- ===== 老师信息卡片 ===== -->
        <div class="profile-section" v-if="hasTeacherInfo">
          <h3 class="dash-card-title">老师信息</h3>
          <div class="profile-info-grid">
            <!-- 顾问 -->
            <template v-if="studentInfo.advisor_name">
              <div class="profile-info-item">
                <span class="profile-label">顾问</span>
                <span class="profile-value">{{ studentInfo.advisor_name }}</span>
              </div>
              <div class="profile-info-item" v-if="studentInfo.advisor_phone">
                <span class="profile-label">顾问电话</span>
                <span class="profile-value">{{ studentInfo.advisor_phone }}</span>
              </div>
            </template>
            <!-- 班主任 -->
            <template v-if="studentInfo.head_teacher_name">
              <div class="profile-info-item">
                <span class="profile-label">班主任</span>
                <span class="profile-value">{{ studentInfo.head_teacher_name }}</span>
              </div>
              <div class="profile-info-item" v-if="studentInfo.head_teacher_phone">
                <span class="profile-label">班主任电话</span>
                <span class="profile-value">{{ studentInfo.head_teacher_phone }}</span>
              </div>
            </template>
            <!-- 授课老师 -->
            <template v-if="studentInfo.class_teacher_name">
              <div class="profile-info-item">
                <span class="profile-label">授课老师</span>
                <span class="profile-value">{{ studentInfo.class_teacher_name }}</span>
              </div>
              <div class="profile-info-item" v-if="studentInfo.class_teacher_phone">
                <span class="profile-label">授课老师电话</span>
                <span class="profile-value">{{ studentInfo.class_teacher_phone }}</span>
              </div>
            </template>
          </div>
        </div>

        <!-- ===== 成绩信息 ===== -->
        <div class="profile-section">
          <h3 class="dash-card-title">考试成绩</h3>
          <div class="table-wrap" v-if="scores && scores.length > 0">
            <table class="data-table">
              <thead>
                <tr>
                  <th>考试次序</th>
                  <th>成绩</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="s in scores" :key="s.exam_order">
                  <td>第 {{ s.exam_order }} 次考试</td>
                  <td :class="scoreClass(s.score)">{{ s.score }}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <p v-else class="empty-hint">暂无成绩记录</p>
        </div>

        <!-- ===== 就业信息 ===== -->
        <div class="profile-section">
          <h3 class="dash-card-title">就业信息</h3>
          <div class="table-wrap" v-if="employment && employment.length > 0">
            <table class="data-table">
              <thead>
                <tr>
                  <th>公司</th>
                  <th>薪资</th>
                  <th>职位</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="e in employment" :key="e.stu_id">
                  <td>{{ e.company || '-' }}</td>
                  <td>{{ e.salary != null ? '¥' + e.salary : '-' }}</td>
                  <td>{{ e.position || '-' }}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <p v-else class="empty-hint">暂无就业记录</p>
        </div>
      </template>
    </div>
  `,

  data() {
    return {
      loading: true,
      error: '',
      studentInfo: null,
      scores: [],
      employment: [],
    }
  },

  computed: {
    hasTeacherInfo() {
      const s = this.studentInfo
      if (!s) return false
      return !!(s.advisor_name || s.head_teacher_name || s.class_teacher_name)
    },
  },

  mounted() {
    this.loadProfile()
  },

  methods: {
    async loadProfile() {
      this.loading = true
      this.error = ''
      try {
        // 通过姓名查询学生信息
        const userName = TokenManager.getName()
        if (!userName) {
          this.error = '未找到用户信息'
          return
        }

        // 1) 查询学生基本信息
        const stuRes = await StudentAPI.query({ name: userName, limit: 100 })
        if (stuRes.code === 200 && stuRes.data && stuRes.data.length > 0) {
          this.studentInfo = stuRes.data[0]
          const stuId = this.studentInfo.stu_id

          // 2) 查询成绩
          if (stuId) {
            const scoreRes = await ScoreAPI.getByStudentId(stuId)
            if (scoreRes.code === 200 && scoreRes.data) {
              this.scores = Array.isArray(scoreRes.data) ? scoreRes.data : [scoreRes.data]
            }
          }

          // 3) 查询就业信息
          if (stuId) {
            const empRes = await EmploymentAPI.query({ stu_id: stuId })
            if (empRes.code === 200 && empRes.data) {
              this.employment = Array.isArray(empRes.data) ? empRes.data : [empRes.data]
            }
          }
        } else {
          this.error = '未查询到学生信息，请联系管理员'
        }
      } catch (e) {
        this.error = e.message || '加载失败'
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
  },
}

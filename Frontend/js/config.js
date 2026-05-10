/**
 * 学生管理系统 - API 配置
 * 后端地址配置
 */

const CONFIG = {
    // 后端API基础地址（根据实际部署修改）
    API_BASE: '',

    // 请求超时时间（毫秒）
    TIMEOUT: 30000,

    // 默认分页大小
    PAGE_SIZE: 10,

    // API路径配置
    API: {
        // 认证模块
        LOGIN: '/login/login',
        REGISTER: '/login/register',
        API_KEY: '/login/api_key',

        // 学生模块
        STUDENT_QUERY: '/students/stu_query',
        STUDENT_ADD: '/students/stu_add',
        STUDENT_UPDATE: '/students/stu_update',
        STUDENT_DELETE: '/students/stu_del',
        STUDENT_GET: '/students/',

        // 教师模块
        TEACHER_QUERY: '/teachers/tc_query',
        TEACHER_ADD: '/teachers/tc_add',
        TEACHER_UPDATE: '/teachers/tc_update/',
        TEACHER_DELETE: '/teachers/tc_del/',
        TEACHER_GET: '/teachers/',

        // 班级模块
        CLASS_QUERY: '/classes/cls_query',
        CLASS_ADD: '/classes/cls_add',
        CLASS_UPDATE: '/classes/cls_update/',
        CLASS_DELETE: '/classes/cls_del/',
        CLASS_GET: '/classes/',

        // 成绩模块
        SCORE_GET: '/scores/',
        SCORE_ADD: '/scores/score_add',
        SCORE_UPDATE: '/scores/score_update',
        SCORE_DELETE: '/scores/score_del',

        // 就业模块
        EMPLOYMENT_QUERY: '/employment/emp_info',
        EMPLOYMENT_ADD: '/employment/emp_add',
        EMPLOYMENT_UPDATE: '/employment/emp_update',
        EMPLOYMENT_DELETE: '/employment/emp_del',
        EMPLOYMENT_RESTORE: '/employment/emp_restore',

        // 统计分析模块
        STAT_AGE_OVER18: '/statistics/age_obove18',
        STAT_SCORE_OVER: '/statistics/score_over',
        STAT_SCORE_LOWER60: '/statistics/score_lower60',
        STAT_CLASS_AVG_SCORE: '/statistics/class_avg_score',
        STAT_STU_COUNT: '/statistics/stu_count/',
        STAT_SALARY_RANK: '/statistics/salary_rank',
        STAT_EMP_TIME: '/statistics/emp_time',
        STAT_CLASS_EMP_TIME: '/statistics/class_emp_time',

        // AI模块
        AI_LIN_DAIYU: '/ai/lin-daiyu',
        AI_TEACHING: '/ai/teaching/chat',
        AI_TEACHING_MEDIA: '/ai/teaching/chat-with-media',
        AI_TEXT2SQL: '/ai/text2sql',
        AI_RAG_ASK: '/ai/rag/ask',
        AI_RAG_HEALTH: '/ai/rag/health',

        // 文件模块
        FILES: '/api/files'
    }
};

// Token管理
const TokenManager = {
    TOKEN_KEY: 'student_system_token',
    USER_KEY: 'student_system_user',
    ROLE_KEY: 'student_system_role',

    save(token, user, role) {
        localStorage.setItem(this.TOKEN_KEY, token);
        localStorage.setItem(this.USER_KEY, user);
        if (role) localStorage.setItem(this.ROLE_KEY, role);
    },

    get() {
        return localStorage.getItem(this.TOKEN_KEY);
    },

    getUser() {
        return localStorage.getItem(this.USER_KEY);
    },

    getRole() {
        return localStorage.getItem(this.ROLE_KEY);
    },

    remove() {
        localStorage.removeItem(this.TOKEN_KEY);
        localStorage.removeItem(this.USER_KEY);
        localStorage.removeItem(this.ROLE_KEY);
    },

    isLoggedIn() {
        return !!this.get();
    }
};

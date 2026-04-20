/**
 * 学生管理系统 - API 请求模块
 * 统一封装所有后端接口调用
 */

const API = {
    // 获取请求头
    getHeaders() {
        const token = TokenManager.get();
        return {
            'Content-Type': 'application/x-www-form-urlencoded',
            'Authorization': `Bearer ${token}`
        };
    },

    getJsonHeaders() {
        const token = TokenManager.get();
        return {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${token}`
        };
    },

    /**
     * 通用GET请求
     */
    async get(url, params = {}) {
        const queryString = new URLSearchParams(params).toString();
        const fullUrl = queryString ? `${url}?${queryString}` : url;

        const response = await fetch(fullUrl, {
            method: 'GET',
            headers: {
                'Authorization': `Bearer ${TokenManager.get()}`
            }
        });
        return this.handleResponse(response);
    },

    /**
     * 通用POST请求（FormData）
     * 注意：不要手动设置 Content-Type，让浏览器自动处理 multipart/form-data
     */
    async postForm(url, data = {}) {
        const formData = new FormData();
        for (const key in data) {
            if (data[key] !== null && data[key] !== undefined && data[key] !== '') {
                formData.append(key, data[key]);
            }
        }

        const response = await fetch(url, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${TokenManager.get()}`
            },
            body: formData
        });
        return this.handleResponse(response);
    },

    /**
     * 通用POST请求（JSON）
     */
    async postJson(url, data = {}) {
        const response = await fetch(url, {
            method: 'POST',
            headers: this.getJsonHeaders(),
            body: JSON.stringify(data)
        });
        return this.handleResponse(response);
    },

    /**
     * 通用PUT请求（FormData）
     * 注意：不要手动设置 Content-Type，让浏览器自动处理 multipart/form-data
     */
    async putForm(url, data = {}) {
        const formData = new FormData();
        for (const key in data) {
            if (data[key] !== null && data[key] !== undefined && data[key] !== '') {
                formData.append(key, data[key]);
            }
        }

        const response = await fetch(url, {
            method: 'PUT',
            headers: {
                'Authorization': `Bearer ${TokenManager.get()}`
            },
            body: formData
        });
        return this.handleResponse(response);
    },

    /**
     * 通用PUT请求（JSON）
     */
    async putJson(url, data = {}) {
        const response = await fetch(url, {
            method: 'PUT',
            headers: this.getJsonHeaders(),
            body: JSON.stringify(data)
        });
        return this.handleResponse(response);
    },

    /**
     * 通用DELETE请求
     */
    async delete(url, params = {}) {
        const queryString = new URLSearchParams(params).toString();
        const fullUrl = queryString ? `${url}?${queryString}` : url;

        const response = await fetch(fullUrl, {
            method: 'DELETE',
            headers: {
                'Authorization': `Bearer ${TokenManager.get()}`
            }
        });
        return this.handleResponse(response);
    },

    /**
     * 处理响应
     */
    async handleResponse(response) {
        if (response.status === 401) {
            TokenManager.remove();
            window.location.href = '/frontend';
            throw new Error('登录已过期，请重新登录');
        }

        const text = await response.text();
        try {
            const data = JSON.parse(text);
            if (response.status >= 400) {
                throw new Error(data.detail || data.message || '请求失败');
            }
            return data;
        } catch (e) {
            if (e.message !== '请求失败') {
                throw new Error(text || '解析响应失败');
            }
            throw e;
        }
    }
};

// ==================== 认证模块 API ====================
const AuthAPI = {
    async login(username, password) {
        const formData = new FormData();
        formData.append('username', username);
        formData.append('password', password);

        const response = await fetch(CONFIG.API.LOGIN, {
            method: 'POST',
            body: formData
            // 注意：不要手动设置 Content-Type，让 fetch 自动处理
        });
        return API.handleResponse(response);
    },

    async register(username, password) {
        return API.postJson(CONFIG.API.REGISTER, { username, password });
    }
};

// ==================== 学生管理 API ====================
const StudentAPI = {
    async query(params = {}) {
        return API.postForm(CONFIG.API.STUDENT_QUERY, params);
    },

    async add(data) {
        return API.postForm(CONFIG.API.STUDENT_ADD, data);
    },

    async update(data) {
        return API.putForm(CONFIG.API.STUDENT_UPDATE, data);
    },

    async delete(stuId) {
        return API.delete(CONFIG.API.STUDENT_DELETE, { stu_id: stuId });
    },

    async getById(stuId) {
        return API.get(CONFIG.API.STUDENT_GET + stuId);
    }
};

// ==================== 教师管理 API ====================
const TeacherAPI = {
    async query(params = {}) {
        return API.get(CONFIG.API.TEACHER_QUERY, params);
    },

    async add(data) {
        return API.postForm(CONFIG.API.TEACHER_ADD, data);
    },

    async update(teacherId, data) {
        return API.putForm(CONFIG.API.TEACHER_UPDATE + teacherId, data);
    },

    async delete(teacherId) {
        return API.delete(CONFIG.API.TEACHER_DELETE + teacherId);
    },

    async getById(teacherId) {
        return API.get(CONFIG.API.TEACHER_GET + teacherId);
    }
};

// ==================== 班级管理 API ====================
const ClassAPI = {
    async query(params = {}) {
        return API.get(CONFIG.API.CLASS_QUERY, params);
    },

    async add(data) {
        return API.postJson(CONFIG.API.CLASS_ADD, data);
    },

    async update(classId, data) {
        const formData = new FormData();
        for (const key in data) {
            if (data[key] !== null && data[key] !== undefined) {
                formData.append(key, data[key]);
            }
        }
        return API.putForm(CONFIG.API.CLASS_UPDATE + classId, data);
    },

    async delete(classId) {
        return API.delete(CONFIG.API.CLASS_DELETE + classId);
    },

    async getById(classId) {
        return API.get(CONFIG.API.CLASS_GET + classId);
    }
};

// ==================== 成绩管理 API ====================
const ScoreAPI = {
    async getByStudentId(stuId) {
        return API.get(CONFIG.API.SCORE_GET + stuId);
    },

    async add(data) {
        return API.postJson(CONFIG.API.SCORE_ADD, data);
    },

    async update(data) {
        // 成绩更新接口使用 JSON body
        return API.putJson(CONFIG.API.SCORE_UPDATE, data);
    },

    async delete(stuId, examOrder = 0) {
        return API.delete(CONFIG.API.SCORE_DELETE, { stu_id: stuId, exam_order: examOrder });
    }
};

// ==================== 就业管理 API ====================
const EmploymentAPI = {
    async query(params = {}) {
        return API.get(CONFIG.API.EMPLOYMENT_QUERY, params);
    },

    async add(data) {
        return API.postJson(CONFIG.API.EMPLOYMENT_ADD, data);
    },

    async update(data) {
        return API.putForm(CONFIG.API.EMPLOYMENT_UPDATE, data);
    },

    async delete(stuId) {
        return API.delete(CONFIG.API.EMPLOYMENT_DELETE, { stu_id: stuId });
    },

    async restore(stuId) {
        return API.postJson(CONFIG.API.EMPLOYMENT_RESTORE, { stu_id: stuId });
    }
};

// ==================== 统计分析 API ====================
const StatisticsAPI = {
    async getAgeOver18(classId = null) {
        const params = classId ? { class_id: classId } : {};
        return API.get(CONFIG.API.STAT_AGE_OVER18, params);
    },

    async getScoreOver(num = 70) {
        return API.get(CONFIG.API.STAT_SCORE_OVER, { num });
    },

    async getScoreLower60(n = 2) {
        return API.get(CONFIG.API.STAT_SCORE_LOWER60, { n });
    },

    async getClassAvgScore(examOrder) {
        return API.get(CONFIG.API.STAT_CLASS_AVG_SCORE, { exam_order: examOrder });
    },

    async getStuCount(classId) {
        return API.get(CONFIG.API.STAT_STU_COUNT + classId);
    },

    async getSalaryRank(rank = 'desc', ranking = null) {
        const params = { rank };
        if (ranking) params.ranking = ranking;
        return API.get(CONFIG.API.STAT_SALARY_RANK, params);
    },

    async getEmpTime(params = {}) {
        return API.get(CONFIG.API.STAT_EMP_TIME, params);
    },

    async getClassEmpTime(classId) {
        const params = classId ? { class_id: classId } : {};
        return API.get(CONFIG.API.STAT_CLASS_EMP_TIME, params);
    }
};

// ==================== AI模块 API ====================
const AIAPI = {
    async chat(message, model = 'deepseek-chat') {
        return API.get(CONFIG.API.AI_CHAT, { message, model });
    },

    async image(prompt) {
        // 后端使用 Query 参数，需要构建 URL
        const url = CONFIG.API.AI_IMAGE + '?prompt=' + encodeURIComponent(prompt);
        const response = await fetch(url, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${TokenManager.get()}`
            }
        });
        return API.handleResponse(response);
    }
};

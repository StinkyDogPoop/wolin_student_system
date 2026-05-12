/**
 * api-client.js — API 客户端层
 * Token管理 + 所有后端接口封装
 */

// ==================== Token管理 ====================
const TokenManager = {
    TOKEN_KEY: 'student_system_token',
    USER_KEY: 'student_system_user',
    ROLE_KEY: 'student_system_role',
    NAME_KEY: 'student_system_name',

    save(token, user, role, name) {
        localStorage.setItem(this.TOKEN_KEY, token);
        localStorage.setItem(this.USER_KEY, user);
        if (role) localStorage.setItem(this.ROLE_KEY, role);
        if (name) localStorage.setItem(this.NAME_KEY, name);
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

    getName() {
        return localStorage.getItem(this.NAME_KEY);
    },

    remove() {
        localStorage.removeItem(this.TOKEN_KEY);
        localStorage.removeItem(this.USER_KEY);
        localStorage.removeItem(this.ROLE_KEY);
        localStorage.removeItem(this.NAME_KEY);
    },

    isLoggedIn() {
        return !!this.get();
    }
};

// ==================== 基础请求封装 ====================
const API = {
    async get(url, params = {}) {
        const qs = new URLSearchParams(params).toString();
        const fullUrl = qs ? `${url}?${qs}` : url;
        const response = await fetch(fullUrl, {
            method: 'GET',
            headers: { 'Authorization': `Bearer ${TokenManager.get()}` }
        });
        return this.handleResponse(response);
    },

    async postForm(url, data = {}) {
        const formData = new FormData();
        for (const key in data) {
            if (data[key] !== null && data[key] !== undefined && data[key] !== '') {
                formData.append(key, data[key]);
            }
        }
        const response = await fetch(url, {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${TokenManager.get()}` },
            body: formData
        });
        return this.handleResponse(response);
    },

    async postJson(url, data = {}) {
        const response = await fetch(url, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${TokenManager.get()}`
            },
            body: JSON.stringify(data)
        });
        return this.handleResponse(response);
    },

    async putForm(url, data = {}) {
        const formData = new FormData();
        for (const key in data) {
            if (data[key] !== null && data[key] !== undefined && data[key] !== '') {
                formData.append(key, data[key]);
            }
        }
        const response = await fetch(url, {
            method: 'PUT',
            headers: { 'Authorization': `Bearer ${TokenManager.get()}` },
            body: formData
        });
        return this.handleResponse(response);
    },

    async putJson(url, data = {}) {
        const response = await fetch(url, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${TokenManager.get()}`
            },
            body: JSON.stringify(data)
        });
        return this.handleResponse(response);
    },

    async delete(url, params = {}) {
        const qs = new URLSearchParams(params).toString();
        const fullUrl = qs ? `${url}?${qs}` : url;
        const response = await fetch(fullUrl, {
            method: 'DELETE',
            headers: { 'Authorization': `Bearer ${TokenManager.get()}` }
        });
        return this.handleResponse(response);
    },

    async deleteJson(url, data = {}) {
        const response = await fetch(url, {
            method: 'DELETE',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${TokenManager.get()}`
            },
            body: JSON.stringify(data)
        });
        return this.handleResponse(response);
    },

    async handleResponse(response) {
        if (response.status === 401) {
            TokenManager.remove();
            // 通知 AppLayout 跳转登录页
            if (window.__onUnauthorized) window.__onUnauthorized();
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

// ==================== 认证模块 ====================
const AuthAPI = {
    async login(username, password) {
        const formData = new FormData();
        formData.append('username', username);
        formData.append('password', password);
        const response = await fetch('/login/login', {
            method: 'POST',
            body: formData
        });
        return API.handleResponse(response);
    },

    async register(username, password, confirmPassword, name, phone, stuId = null) {
        const body = { username, password, confirm_password: confirmPassword, name, phone };
        if (stuId) body.stu_id = parseInt(stuId);
        return API.postJson('/login/register', body);
    },
};

// ==================== 学生管理 ====================
const StudentAPI = {
    async query(params = {}) {
        return API.postForm('/students/stu_query', params);
    },
    async add(data) {
        return API.postForm('/students/stu_add', data);
    },
    async update(data) {
        return API.putForm('/students/stu_update', data);
    },
    async delete(stuId) {
        return API.delete('/students/stu_del', { stu_id: stuId });
    },
    async getById(stuId) {
        return API.get('/students/' + stuId);
    },
    async batchAssignClass(stuIds, classId) {
        return API.putJson('/students/batch-assign-class', { stu_ids: stuIds, class_id: classId });
    },
    async batchDelete(stuIds) {
        return API.deleteJson('/students/batch-delete', { stu_ids: stuIds });
    }
};

// ==================== 教师管理 ====================
const TeacherAPI = {
    async query(params = {}) {
        return API.get('/teachers/tc_query', params);
    },
    async add(data) {
        return API.postForm('/teachers/tc_add', data);
    },
    async update(teacherId, data) {
        return API.putForm('/teachers/tc_update/' + teacherId, data);
    },
    async delete(teacherId) {
        return API.delete('/teachers/tc_del/' + teacherId);
    },
    async getById(teacherId) {
        return API.get('/teachers/' + teacherId);
    }
};

// ==================== 班级管理 ====================
const ClassAPI = {
    async query(params = {}) {
        return API.get('/classes/cls_query', params);
    },
    async add(data) {
        return API.postJson('/classes/cls_add', data);
    },
    async update(classId, data) {
        return API.putForm('/classes/cls_update/' + classId, data);
    },
    async delete(classId) {
        return API.delete('/classes/cls_del/' + classId);
    },
    async getById(classId) {
        return API.get('/classes/' + classId);
    }
};

// ==================== 成绩管理 ====================
const ScoreAPI = {
    async getByStudentId(stuId) {
        return API.get('/scores/' + stuId);
    },
    async add(data) {
        return API.postJson('/scores/score_add', data);
    },
    async update(data) {
        return API.putJson('/scores/score_update', data);
    },
    async delete(stuId, examOrder = 0) {
        return API.delete('/scores/score_del', { stu_id: stuId, exam_order: examOrder });
    },
    async batchDelete(scoreIds) {
        return API.deleteJson('/scores/batch-delete', { score_ids: scoreIds });
    }
};

// ==================== 就业管理 ====================
const EmploymentAPI = {
    async query(params = {}) {
        return API.get('/employment/emp_info', params);
    },
    async add(data) {
        return API.postJson('/employment/emp_add', data);
    },
    async update(data) {
        return API.putForm('/employment/emp_update', data);
    },
    async delete(stuId) {
        return API.delete('/employment/emp_del', { stu_id: stuId });
    },
    async restore(stuId) {
        return API.postJson('/employment/emp_restore', { stu_id: stuId });
    }
};

// ==================== 学生助手 Agent（原林黛玉Agent） ====================
const LinDaiyuAPI = {
    async chat(message, sessionId = null, persona = 'lin_daiyu') {
        let url = '/ai/lin-daiyu?message=' + encodeURIComponent(message) + '&persona=' + encodeURIComponent(persona);
        if (sessionId) url += '&session_id=' + encodeURIComponent(sessionId);
        const response = await fetch(url, {
            method: 'GET',
            headers: { 'Authorization': `Bearer ${TokenManager.get()}` }
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.message || data.detail || '请求失败');
        return {
            content: data.content,
            emotion: data.emotion,
            images: data.images || []
        };
    },

    async chatWithMedia(message, files, sessionId = null, persona = 'lin_daiyu') {
        const formData = new FormData();
        formData.append('message', message);
        formData.append('persona', persona);
        if (sessionId) formData.append('session_id', sessionId);
        if (files && files.length > 0) {
            for (let i = 0; i < files.length; i++) {
                formData.append('files', files[i]);
            }
        }
        const response = await fetch('/ai/lin-daiyu/chat-with-media', {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${TokenManager.get()}` },
            body: formData
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.message || data.detail || '请求失败');
        return {
            content: data.content,
            emotion: data.emotion,
            images: data.images || [],
            parsed_media: data.parsed_media || []
        };
    },

    async fetchPersonas() {
        const response = await fetch('/ai/student-assistant/personas', {
            method: 'GET',
            headers: { 'Authorization': `Bearer ${TokenManager.get()}` }
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.message || data.detail || '请求失败');
        return data.personas || [];
    },

    async uploadFile(file) {
        const formData = new FormData();
        formData.append('file', file);
        const response = await fetch('/api/files/upload', {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${TokenManager.get()}` },
            body: formData
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.message || data.detail || '上传失败');
        return {
            file_id: data.file_id,
            original_name: data.original_name,
            file_type: data.file_type,
            size: data.size
        };
    },

    async realtimeSpeechToText(audioBase64, format = 'wav') {
        const formData = new FormData();
        formData.append('audio_data', audioBase64);
        formData.append('format', format);
        const response = await fetch('/api/files/parse-realtime-audio', {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${TokenManager.get()}` },
            body: formData
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.message || data.detail || '请求失败');
        return {
            success: data.success,
            content: data.content,
            error: data.error
        };
    }
};

// ==================== 教学助手 Agent ====================
const TeachingAPI = {
    async chat(message, sessionId = null) {
        let url = '/ai/teaching/chat?message=' + encodeURIComponent(message);
        if (sessionId) url += '&session_id=' + encodeURIComponent(sessionId);
        const response = await fetch(url, {
            method: 'GET',
            headers: { 'Authorization': `Bearer ${TokenManager.get()}` }
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.message || data.detail || '请求失败');
        return {
            content: data.content || '',
            tool_calls: data.tool_calls || [],
            download_files: data.download_files || [],
            images: data.images || []
        };
    },

    async chatWithMedia(message, files, sessionId = null) {
        const formData = new FormData();
        formData.append('message', message);
        if (sessionId) formData.append('session_id', sessionId);
        if (files && files.length > 0) {
            for (const file of files) formData.append('files', file);
        }
        const response = await fetch('/ai/teaching/chat-with-media', {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${TokenManager.get()}` },
            body: formData
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.message || data.detail || '请求失败');
        return {
            content: data.content || '',
            tool_calls: data.tool_calls || [],
            parsed_files: data.parsed_files || [],
            download_files: data.download_files || [],
            images: data.images || []
        };
    },

    async downloadFile(fileId, filename) {
        const response = await fetch('/api/files/download/' + fileId, {
            headers: { 'Authorization': `Bearer ${TokenManager.get()}` }
        });
        if (!response.ok) throw new Error('下载失败');
        const blob = await response.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
    },

    async realtimeSpeechToText(audioBase64, format = 'wav') {
        const formData = new FormData();
        formData.append('audio_data', audioBase64);
        formData.append('format', format);
        const response = await fetch('/api/files/parse-realtime-audio', {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${TokenManager.get()}` },
            body: formData
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.message || data.detail || '请求失败');
        return {
            success: data.success,
            content: data.content,
            error: data.error
        };
    }
};

// ==================== RAG 知识库问答 ====================
const RAGAPI = {
    async ask(question, opts = {}) {
        return API.postJson('/ai/rag/ask/v2', {
            question,
            top_k_chunks: opts.topKChunks || 3,
            top_k_qa: opts.topKQa || 2,
            kb_id: opts.kbId || null,
            session_id: opts.sessionId || null,
            enable_rerank: opts.enableRerank !== false,
            enable_query_rewriting: opts.enableQueryRewriting !== false
        });
    },

    // --- 知识库管理 ---
    async createKB(data) {
        return API.postJson('/ai/rag/knowledge-bases', data);
    },
    async listKBs() {
        return API.get('/ai/rag/knowledge-bases');
    },
    async getKB(kbId) {
        return API.get('/ai/rag/knowledge-bases/' + kbId);
    },
    async updateKB(kbId, data) {
        return API.putJson('/ai/rag/knowledge-bases/' + kbId, data);
    },
    async deleteKB(kbId) {
        return API.delete('/ai/rag/knowledge-bases/' + kbId);
    },
    async getKBStats(kbId) {
        return API.get('/ai/rag/knowledge-bases/' + kbId + '/stats');
    },

    // --- 文档管理 ---
    async uploadDoc(kbId, file, opts = {}) {
        const formData = new FormData();
        formData.append('file', file);
        formData.append('chunk_size', opts.chunk_size ?? 1200);
        formData.append('chunk_overlap', opts.chunk_overlap ?? 120);
        if (opts.chunk_method) formData.append('chunk_method', opts.chunk_method);
        const response = await fetch('/ai/rag/knowledge-bases/' + kbId + '/documents', {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${TokenManager.get()}` },
            body: formData
        });
        return API.handleResponse(response);
    },
    async listDocs(kbId) {
        return API.get('/ai/rag/knowledge-bases/' + kbId + '/documents');
    },
    async getDocStatus(kbId, docId) {
        return API.get('/ai/rag/knowledge-bases/' + kbId + '/documents/' + docId);
    },
    async deleteDoc(kbId, docId) {
        return API.delete('/ai/rag/knowledge-bases/' + kbId + '/documents/' + docId);
    },

    // --- QA对管理 ---
    async addQAPairs(kbId, pairs) {
        return API.postJson('/ai/rag/knowledge-bases/' + kbId + '/qa-pairs', { qa_pairs: pairs });
    },

    // --- 会话管理 ---
    async createSession(kbId = null, title = null) {
        const formData = new FormData();
        if (kbId) formData.append('kb_id', kbId);
        if (title) formData.append('title', title);
        const response = await fetch('/ai/rag/sessions', {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${TokenManager.get()}` },
            body: formData
        });
        return API.handleResponse(response);
    },
    async listSessions() {
        return API.get('/ai/rag/sessions');
    },
    async getSessionMessages(sessionId) {
        return API.get('/ai/rag/sessions/' + sessionId);
    },
    async deleteSession(sessionId) {
        return API.delete('/ai/rag/sessions/' + sessionId);
    },

    // --- 用户偏好 ---
    async getPreferences() {
        return API.get('/ai/rag/preferences');
    },
    async updatePreferences(data) {
        return API.putJson('/ai/rag/preferences', data);
    }
};

// ==================== 文件管理 ====================
const FileAPI = {
    async upload(file) {
        const formData = new FormData();
        formData.append('file', file);
        const response = await fetch('/api/files/upload', {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${TokenManager.get()}` },
            body: formData
        });
        return API.handleResponse(response);
    },
    async list(fileType = null) {
        let url = '/api/files/list';
        if (fileType) url += '?file_type=' + fileType;
        const response = await fetch(url, {
            method: 'GET',
            headers: { 'Authorization': `Bearer ${TokenManager.get()}` }
        });
        return API.handleResponse(response);
    },
    async delete(fileId) {
        return API.delete('/api/files/' + fileId);
    },
    downloadUrl(fileId) {
        return '/api/files/download/' + fileId;
    }
};

// ── 统一 AI 聊天入口 ─────────────────────────────────────────
// 内部自动按 agent_type + 意图分类路由到最合适的模型和工具集
const UnifiedChatAPI = {
    /**
     * 统一聊天（替代分别调用 LinDaiyuAPI / TeachingAPI / RAGAPI）
     * @param {string} message - 用户输入
     * @param {string} agentType - "lin" | "teaching" | "rag"
     * @param {string} [sessionId] - 会话 ID
     * @param {string} [persona] - 角色标识（仅 agent_type=lin）
     * @returns {Promise<object>} 响应格式按 agent_type 自适应
     */
    async chat(message, agentType = 'lin', sessionId = null, persona = null, kbId = null) {
        const body = { message, agent_type: agentType };
        if (sessionId) body.session_id = sessionId;
        if (persona) body.persona = persona;
        if (kbId) body.kb_id = kbId;

        const response = await fetch('/ai/chat', {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${TokenManager.get()}`,
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(body),
        });
        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.message || data.detail || '请求失败');
        }
        return data;
    },

    /**
     * 统一聊天 — 支持文件上传
     * @param {string} message - 用户输入
     * @param {File[]} files - 上传的文件列表
     * @param {string} agentType - "lin" | "teaching" | "rag"
     * @param {string} [sessionId] - 会话 ID
     * @param {string} [persona] - 角色标识（仅 agent_type=lin）
     * @returns {Promise<object>}
     */
    async chatWithMedia(message, files, agentType = 'lin', sessionId = null, persona = null, kbId = null) {
        const formData = new FormData();
        formData.append('message', message || '请分析这个文件');
        formData.append('agent_type', agentType);
        if (sessionId) formData.append('session_id', sessionId);
        if (persona) formData.append('persona', persona);
        if (kbId) formData.append('kb_id', kbId);
        files.forEach(f => formData.append('files', f));

        const response = await fetch('/ai/chat/media', {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${TokenManager.get()}` },
            body: formData,
        });
        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.message || data.detail || '请求失败');
        }
        return data;
    },
};

// ── 暴露到全局（与 Vue 版本 CDN 模式兼容）───────────────────
window.TokenManager = TokenManager;
window.API = API;
window.AuthAPI = AuthAPI;
window.StudentAPI = StudentAPI;
window.TeacherAPI = TeacherAPI;
window.ClassAPI = ClassAPI;
window.ScoreAPI = ScoreAPI;
window.EmploymentAPI = EmploymentAPI;
window.LinDaiyuAPI = LinDaiyuAPI;
window.TeachingAPI = TeachingAPI;
window.RAGAPI = RAGAPI;
window.FileAPI = FileAPI;
window.UnifiedChatAPI = UnifiedChatAPI;

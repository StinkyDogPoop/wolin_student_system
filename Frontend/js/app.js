/**
 * 沃林学生管理系统 - 业务逻辑
 * 包含所有页面交互逻辑
 */

// ==================== 全局状态 ====================
const AppState = {
    currentPage: 'students',
    currentUser: null,
    currentRole: null,
    studentPage: 1,
    teacherPage: 1,
    classPage: 0,
    employmentPage: 1,
    classList: []
};

// ==================== 初始化 ====================
document.addEventListener('DOMContentLoaded', () => {
    initAuth();
    initSidebar();
    initModals();
    initStudentPage();
    initTeacherPage();
    initClassPage();
    initScorePage();
    initEmploymentPage();
    initStatisticsPage();
    initLinDaiyuPage();
    initRAGPage();
    initApiKeyPage();
});

// ==================== 认证相关 ====================
function initAuth() {
    const loginForm = document.getElementById('login-form');
    const registerForm = document.getElementById('register-form');
    const logoutBtn = document.getElementById('logout-btn');

    // 登录
    if (loginForm) {
        loginForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const username = document.getElementById('login-username').value;
            const password = document.getElementById('login-password').value;

            try {
                const result = await AuthAPI.login(username, password);
                if (result.access_token) {
                    TokenManager.save(result.access_token, username, result.data?.role);
                    AppState.currentUser = username;
                    AppState.currentRole = result.data?.role;
                    showAppPage();
                    showToast('登录成功', 'success');
                    loadClassList();
                } else {
                    showToast(result.message || '登录失败', 'error');
                }
            } catch (error) {
                showToast(error.message, 'error');
            }
        });
    }

    // 注册
    if (registerForm) {
        registerForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const username = document.getElementById('reg-username').value;
        const password = document.getElementById('reg-password').value;
        const confirm = document.getElementById('reg-confirm').value;

        if (password !== confirm) {
            showToast('两次密码输入不一致', 'error');
            return;
        }

        try {
            const result = await AuthAPI.register(username, password);
            if (result.code === 200) {
                showToast('注册成功，请登录', 'success');
                showLoginForm();
            } else {
                showToast(result.message || '注册失败', 'error');
            }
        } catch (error) {
            showToast(error.message, 'error');
        }
    });
    }

    // 退出登录
    if (logoutBtn) {
        logoutBtn.addEventListener('click', () => {
        TokenManager.remove();
        ApiKeyManager.remove();
        showAuthPage();
        showToast('已退出登录', 'info');
    });
    }

    // 切换登录/注册
    const showRegisterLink = document.getElementById('show-register');
    const showLoginLink = document.getElementById('show-login');
    if (showRegisterLink) {
        showRegisterLink.addEventListener('click', (e) => {
            e.preventDefault();
            showRegisterForm();
        });
    }
    if (showLoginLink) {
        showLoginLink.addEventListener('click', (e) => {
            e.preventDefault();
            showLoginForm();
        });
    }

    // 检查登录状态
    if (TokenManager.isLoggedIn()) {
        AppState.currentUser = TokenManager.getUser();
        AppState.currentRole = TokenManager.getRole();
        showAppPage();
        loadClassList();
    } else {
        showAuthPage();
    }
}

function showLoginForm() {
    document.getElementById('login-form').style.display = 'block';
    document.getElementById('register-form').style.display = 'none';
}

function showRegisterForm() {
    document.getElementById('login-form').style.display = 'none';
    document.getElementById('register-form').style.display = 'block';
}

function showAuthPage() {
    document.getElementById('auth-page').style.display = 'flex';
    document.getElementById('app-page').style.display = 'none';
}

function showAppPage() {
    document.getElementById('auth-page').style.display = 'none';
    document.getElementById('app-page').style.display = 'block';
    document.getElementById('current-user').textContent = AppState.currentUser;

    // 教师角色显示 Agent 切换按钮
    const switchBtn = document.getElementById('btn-agent-switch');
    if (switchBtn) {
        switchBtn.style.display = AppState.currentRole === 'teacher' ? 'inline-block' : 'none';
    }

    // 检查林黛玉页面用户是否变化，变化则重置
    const currentUser = TokenManager.getUser();
    if (daiYuLastUser !== null && daiYuLastUser !== currentUser) {
        daiYuSessionId = null;
        daiYuLastUser = currentUser;
        const chatBox = document.getElementById('daiyu-chat-box');
        if (chatBox) {
            // 只清空用户和助手消息，保留问候语
            const welcomeMsg = chatBox.querySelector('.daiyu-welcome');
            chatBox.innerHTML = '';
            if (welcomeMsg) chatBox.appendChild(welcomeMsg);
        }
    }
}

// ==================== 侧边栏 ====================
function initSidebar() {
    const toggle = document.getElementById('sidebar-toggle');
    const sidebar = document.getElementById('sidebar');
    const navItems = document.querySelectorAll('.nav-item');

    toggle.addEventListener('click', () => {
        sidebar.classList.toggle('active');
    });

    navItems.forEach(item => {
        item.addEventListener('click', (e) => {
            e.preventDefault();
            const page = item.dataset.page;
            switchPage(page);
            sidebar.classList.remove('active');
        });
    });
}

function switchPage(pageName) {
    // 更新导航状态
    document.querySelectorAll('.nav-item').forEach(item => {
        item.classList.toggle('active', item.dataset.page === pageName);
    });

    // 更新页面显示
    document.querySelectorAll('.page').forEach(page => {
        page.classList.toggle('active', page.id === `page-${pageName}`);
    });

    AppState.currentPage = pageName;

    // 加载页面数据
    switch (pageName) {
        case 'students':
            loadStudents(1);
            break;
        case 'teachers':
            loadTeachers(1);
            break;
        case 'classes':
            loadClasses(0);
            break;
        case 'scores':
            break;
        case 'employment':
            loadEmployment(1);
            break;
        case 'statistics':
            loadClassListForStats();
            break;
        case 'text2sql':
            initText2SQLPage();
            break;
        case 'rag':
            break;
    }
}

// ==================== 模态框管理 ====================
function initModals() {
    // 关闭按钮
    document.querySelectorAll('.modal-close').forEach(btn => {
        btn.addEventListener('click', () => {
            const modal = btn.closest('.modal');
            if (modal) closeModal(modal.id);
        });
    });

    // 点击背景关闭
    document.querySelectorAll('.modal').forEach(modal => {
        modal.addEventListener('click', (e) => {
            if (e.target === modal) closeModal(modal.id);
        });
    });
}

function openModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.add('active');
    }
}

function closeModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.remove('active');
    }
}

// ==================== 学生管理 ====================
function initStudentPage() {
    // 添加学生
    document.getElementById('btn-add-student').addEventListener('click', () => {
        document.getElementById('modal-student-title').textContent = '添加学生';
        document.getElementById('form-student').reset();
        document.getElementById('student-stu-id').value = '';
        openModal('modal-student');
    });

    // 搜索
    document.getElementById('btn-search-student').addEventListener('click', () => {
        loadStudents(1);
    });

    // 重置
    document.getElementById('btn-reset-student').addEventListener('click', () => {
        document.querySelectorAll('#page-students .search-row input, #page-students .search-row select').forEach(el => {
            if (el.tagName === 'SELECT') el.selectedIndex = 0;
            else el.value = '';
        });
        loadStudents(1);
    });

    // 保存学生
    document.getElementById('btn-save-student').addEventListener('click', saveStudent);
}

async function loadStudents(page = 1) {
    AppState.studentPage = page;
    const tbody = document.getElementById('student-tbody');
    tbody.innerHTML = '<tr><td colspan="10" class="empty-row">加载中...</td></tr>';

    try {
        const params = {
            page: page,
            limit: CONFIG.PAGE_SIZE,
            is_deleted: document.getElementById('search-is-deleted').value || 0
        };

        const stuId = document.getElementById('search-stu-id').value;
        const name = document.getElementById('search-name').value;
        const classId = document.getElementById('search-class').value;
        const gender = document.getElementById('search-gender').value;
        const origin = document.getElementById('search-origin').value;
        const major = document.getElementById('search-major').value;
        const education = document.getElementById('search-education').value;

        if (stuId) params.stu_id = stuId;
        if (name) params.name = name;
        if (classId) params.class_id = classId;
        if (gender) params.gender = gender;
        if (origin) params.origin = origin;
        if (major) params.major = major;
        if (education) params.education = education;

        const result = await StudentAPI.query(params);

        // 后端返回格式: {"如下": [...], "total-value": n}
        const students = result['如下'] || result.data || [];
        const totalCount = result['total-value'] || students.length;
        const totalPages = Math.ceil(totalCount / CONFIG.PAGE_SIZE) || 1;

        if (students.length > 0) {
            tbody.innerHTML = students.map(student => `
                <tr>
                    <td>${student.stu_id || student.id || '-'}</td>
                    <td>${student.name || '-'}</td>
                    <td>${student.gender || '-'}</td>
                    <td>${student.age || '-'}</td>
                    <td>${student.class_name || student.class_id || '-'}</td>
                    <td>${student.origin || '-'}</td>
                    <td>${student.major || '-'}</td>
                    <td>${student.education || '-'}</td>
                    <td>${student.enroll_time || '-'}</td>
                    <td class="action-btns">
                        <button class="action-btn edit" onclick="editStudent(${student.stu_id || student.id})">编辑</button>
                        <button class="action-btn delete" onclick="deleteStudent(${student.stu_id || student.id})">${params.is_deleted == '1' ? '删除' : '移除'}</button>
                    </td>
                </tr>
            `).join('');

            renderPagination('student-pagination', totalPages, page, (p) => loadStudents(p));
        } else {
            tbody.innerHTML = '<tr><td colspan="10" class="empty-row">暂无数据</td></tr>';
            document.getElementById('student-pagination').innerHTML = '';
        }
    } catch (error) {
        tbody.innerHTML = `<tr><td colspan="10" class="empty-row">加载失败: ${error.message}</td></tr>`;
    }
}

async function editStudent(stuId) {
    try {
        const result = await StudentAPI.getById(stuId);
        const student = result.data;

        document.getElementById('modal-student-title').textContent = '编辑学生';
        document.getElementById('student-stu-id').value = stuId;
        document.getElementById('student-name').value = student.name || '';
        document.getElementById('student-gender').value = student.gender || '';
        document.getElementById('student-age').value = student.age || '';
        document.getElementById('student-origin').value = student.origin || '';
        document.getElementById('student-graduate-school').value = student.graduate_school || '';
        document.getElementById('student-major').value = student.major || '';
        document.getElementById('student-education').value = student.education || '';
        document.getElementById('student-enroll-time').value = student.enroll_time || '';
        document.getElementById('student-graduate-time').value = student.graduate_time || '';
        document.getElementById('student-advisor-id').value = student.advisor_id || '';
        document.getElementById('student-class-id').value = student.class_id || '';

        openModal('modal-student');
    } catch (error) {
        showToast(error.message, 'error');
    }
}

async function saveStudent() {
    const stuId = document.getElementById('student-stu-id').value;
    const data = {
        class_id: document.getElementById('student-class-id').value,
        name: document.getElementById('student-name').value,
        gender: document.getElementById('student-gender').value,
        age: document.getElementById('student-age').value || null,
        origin: document.getElementById('student-origin').value,
        graduate_school: document.getElementById('student-graduate-school').value,
        major: document.getElementById('student-major').value,
        education: document.getElementById('student-education').value,
        enroll_time: document.getElementById('student-enroll-time').value || null,
        graduate_time: document.getElementById('student-graduate-time').value || null,
        advisor_id: document.getElementById('student-advisor-id').value
    };

    if (!data.name || !data.class_id || !data.advisor_id) {
        showToast('请填写必填项', 'error');
        return;
    }

    try {
        let result;
        if (stuId) {
            data.stu_id = stuId;
            result = await StudentAPI.update(data);
        } else {
            result = await StudentAPI.add(data);
        }

        if (result.code === 200) {
            showToast(stuId ? '修改成功' : '添加成功', 'success');
            closeModal('modal-student');
            loadStudents(AppState.studentPage);
        } else {
            showToast(result.message || '操作失败', 'error');
        }
    } catch (error) {
        showToast(error.message, 'error');
    }
}

async function deleteStudent(stuId) {
    if (!confirm('确定要删除该学生吗？')) return;

    try {
        const result = await StudentAPI.delete(stuId);
        if (result.code === 200) {
            showToast('删除成功', 'success');
            loadStudents(AppState.studentPage);
        } else {
            showToast(result.message || '删除失败', 'error');
        }
    } catch (error) {
        showToast(error.message, 'error');
    }
}

// ==================== 教师管理 ====================
function initTeacherPage() {
    document.getElementById('btn-add-teacher').addEventListener('click', () => {
        document.getElementById('modal-teacher-title').textContent = '添加教师';
        document.getElementById('form-teacher').reset();
        document.getElementById('teacher-id').value = '';
        openModal('modal-teacher');
    });

    document.getElementById('btn-search-teacher').addEventListener('click', () => loadTeachers(1));
    document.getElementById('btn-reset-teacher').addEventListener('click', () => {
        document.querySelectorAll('#page-teachers .search-row input, #page-teachers .search-row select').forEach(el => {
            if (el.tagName === 'SELECT') el.selectedIndex = 0;
            else el.value = '';
        });
        loadTeachers(1);
    });

    document.getElementById('btn-save-teacher').addEventListener('click', saveTeacher);
}

async function loadTeachers(page = 1) {
    AppState.teacherPage = page;
    const tbody = document.getElementById('teacher-tbody');
    tbody.innerHTML = '<tr><td colspan="6" class="empty-row">加载中...</td></tr>';

    try {
        const pageSize = parseInt(document.getElementById('search-tea-page-size').value) || 10;
        const params = {
            page: page,
            size: pageSize
        };

        const name = document.getElementById('search-tea-name').value;
        const phone = document.getElementById('search-tea-phone').value;
        const gender = document.getElementById('search-tea-gender').value;
        const position = document.getElementById('search-tea-position').value;

        if (name) params.name_search = name;
        if (phone) params.phone_search = phone;
        if (gender) params.gender_search = gender;
        if (position) params.position_search = position;

        console.log('教师查询请求 - 页码:', page, '每页数量:', pageSize, '参数:', params);
        const result = await TeacherAPI.query(params);
        console.log('教师查询响应:', result);

        if (result.data && result.data.length > 0) {
            tbody.innerHTML = result.data.map(teacher => `
                <tr>
                    <td>${teacher.teacher_id}</td>
                    <td>${teacher.name}</td>
                    <td>${teacher.gender || '-'}</td>
                    <td>${teacher.phone || '-'}</td>
                    <td>${teacher.position || '-'}</td>
                    <td class="action-btns">
                        <button class="action-btn edit" onclick="editTeacher(${teacher.teacher_id})">编辑</button>
                        <button class="action-btn delete" onclick="deleteTeacher(${teacher.teacher_id})">删除</button>
                    </td>
                </tr>
            `).join('');

            // 稳定的分页策略：如果返回数据 < 每页数量，说明是最后一页
            // 如果返回数据 >= 每页数量，预估总页数（保守估计增加 10 页）
            const isLastPage = result.data.length < pageSize;
            const estimatedTotalPages = isLastPage ? page : page + 10;
            console.log('分页判断 - 返回数量:', result.data.length, '每页:', pageSize, '是否最后一页:', isLastPage, '预估总页数:', estimatedTotalPages);
            renderPagination('teacher-pagination', estimatedTotalPages, page, (p) => loadTeachers(p));
        } else {
            tbody.innerHTML = '<tr><td colspan="6" class="empty-row">暂无数据</td></tr>';
            document.getElementById('teacher-pagination').innerHTML = '';
        }
    } catch (error) {
        console.error('教师列表加载失败:', error);
        tbody.innerHTML = `<tr><td colspan="6" class="empty-row">加载失败: ${error.message}</td></tr>`;
    }
}

async function editTeacher(teacherId) {
    try {
        const result = await TeacherAPI.getById(teacherId);
        const teacher = result.data;

        document.getElementById('modal-teacher-title').textContent = '编辑教师';
        document.getElementById('teacher-id').value = teacherId;
        document.getElementById('teacher-name').value = teacher.name || '';
        document.getElementById('teacher-gender').value = teacher.gender || '';
        document.getElementById('teacher-position').value = teacher.position || '';
        document.getElementById('teacher-phone').value = teacher.phone || '';

        openModal('modal-teacher');
    } catch (error) {
        showToast(error.message, 'error');
    }
}

async function saveTeacher() {
    const teacherId = document.getElementById('teacher-id').value;
    const data = {
        name: document.getElementById('teacher-name').value,
        gender: document.getElementById('teacher-gender').value,
        position: document.getElementById('teacher-position').value,
        phone: document.getElementById('teacher-phone').value
    };

    if (!data.name) {
        showToast('请填写教师姓名', 'error');
        return;
    }

    try {
        let result;
        if (teacherId) {
            result = await TeacherAPI.update(teacherId, data);
        } else {
            result = await TeacherAPI.add(data);
        }

        if (result.code === 200) {
            showToast(teacherId ? '修改成功' : '添加成功', 'success');
            closeModal('modal-teacher');
            loadTeachers(AppState.teacherPage);
        } else {
            showToast(result.message || result.detail || '操作失败', 'error');
        }
    } catch (error) {
        showToast(error.message, 'error');
    }
}

async function deleteTeacher(teacherId) {
    if (!confirm('确定要删除该教师吗？')) return;

    try {
        const result = await TeacherAPI.delete(teacherId);
        if (result.code === 200) {
            showToast('删除成功', 'success');
            loadTeachers(AppState.teacherPage);
        } else {
            showToast(result.detail || '删除失败', 'error');
        }
    } catch (error) {
        showToast(error.message, 'error');
    }
}

// ==================== 班级管理 ====================
function initClassPage() {
    document.getElementById('btn-add-class').addEventListener('click', () => {
        document.getElementById('modal-class-title').textContent = '创建班级';
        document.getElementById('form-class').reset();
        document.getElementById('class-id').value = '';
        openModal('modal-class');
    });

    document.getElementById('btn-search-class').addEventListener('click', () => loadClasses(0));
    document.getElementById('btn-reset-class').addEventListener('click', () => {
        document.querySelectorAll('#page-classes .search-row input').forEach(el => el.value = '');
        loadClasses(0);
    });

    document.getElementById('btn-save-class').addEventListener('click', saveClass);
}

async function loadClasses(skip = 0) {
    AppState.classPage = skip;
    const tbody = document.getElementById('class-tbody');
    tbody.innerHTML = '<tr><td colspan="6" class="empty-row">加载中...</td></tr>';

    try {
        const params = {
            skip: skip,
            limit: CONFIG.PAGE_SIZE
        };

        const className = document.getElementById('search-class-name').value;
        const headTeacher = document.getElementById('search-head-teacher').value;
        const teacherId = document.getElementById('search-teacher-id').value;
        const startTime = document.getElementById('search-start-time').value;

        if (className) params.class_name = className;
        if (headTeacher) params.head_teacher_id = headTeacher;
        if (teacherId) params.teacher_id = teacherId;
        if (startTime) params.start_time = startTime;

        const result = await ClassAPI.query(params);

        if (result.data && result.data.length > 0) {
            tbody.innerHTML = result.data.map(cls => `
                <tr>
                    <td>${cls.class_id}</td>
                    <td>${cls.class_name}</td>
                    <td>${cls.start_time || '-'}</td>
                    <td>${cls.head_teacher_id || '-'}</td>
                    <td>${cls.teacher_id || '-'}</td>
                    <td class="action-btns">
                        <button class="action-btn edit" onclick="editClass(${cls.class_id})">编辑</button>
                        <button class="action-btn delete" onclick="deleteClass(${cls.class_id})">删除</button>
                    </td>
                </tr>
            `).join('');

            const totalPages = Math.ceil((result.count || result.data.length) / CONFIG.PAGE_SIZE);
            const currentPage = Math.floor(skip / CONFIG.PAGE_SIZE) + 1;
            renderPagination('class-pagination', totalPages, currentPage, (p) => loadClasses((p - 1) * CONFIG.PAGE_SIZE));
        } else {
            tbody.innerHTML = '<tr><td colspan="6" class="empty-row">暂无数据</td></tr>';
            document.getElementById('class-pagination').innerHTML = '';
        }
    } catch (error) {
        tbody.innerHTML = `<tr><td colspan="6" class="empty-row">加载失败: ${error.message}</td></tr>`;
    }
}

async function editClass(classId) {
    try {
        const result = await ClassAPI.getById(classId);
        const cls = result.data;

        document.getElementById('modal-class-title').textContent = '编辑班级';
        document.getElementById('class-id').value = classId;
        document.getElementById('class-name').value = cls.class_name || '';
        document.getElementById('class-start-time').value = cls.start_time || '';
        document.getElementById('class-head-teacher-id').value = cls.head_teacher_id || '';
        document.getElementById('class-teacher-id').value = cls.teacher_id || '';

        openModal('modal-class');
    } catch (error) {
        showToast(error.message, 'error');
    }
}

async function saveClass() {
    const classId = document.getElementById('class-id').value;
    const data = {
        class_name: document.getElementById('class-name').value,
        start_time: document.getElementById('class-start-time').value || null,
        head_teacher_id: document.getElementById('class-head-teacher-id').value,
        teacher_id: document.getElementById('class-teacher-id').value
    };

    if (!data.class_name || !data.head_teacher_id || !data.teacher_id) {
        showToast('请填写必填项', 'error');
        return;
    }

    try {
        let result;
        if (classId) {
            result = await ClassAPI.update(classId, data);
        } else {
            result = await ClassAPI.add(data);
        }

        if (result.code === 200) {
            showToast(classId ? '修改成功' : '创建成功', 'success');
            closeModal('modal-class');
            loadClasses(AppState.classPage);
            loadClassList();
        } else {
            showToast(result.message || '操作失败', 'error');
        }
    } catch (error) {
        showToast(error.message, 'error');
    }
}

async function deleteClass(classId) {
    if (!confirm('确定要删除该班级吗？')) return;

    try {
        const result = await ClassAPI.delete(classId);
        if (result.code === 200) {
            showToast('删除成功', 'success');
            loadClasses(AppState.classPage);
            loadClassList();
        } else {
            showToast(result.message || '删除失败', 'error');
        }
    } catch (error) {
        showToast(error.message, 'error');
    }
}

// ==================== 成绩管理 ====================
function initScorePage() {
    document.getElementById('btn-add-score').addEventListener('click', () => {
        document.getElementById('modal-score-title').textContent = '录入成绩';
        document.getElementById('form-score').reset();
        openModal('modal-score');
    });

    document.getElementById('btn-search-score').addEventListener('click', searchScore);
    document.getElementById('btn-save-score').addEventListener('click', saveScore);

    // 回车搜索
    document.getElementById('search-score-stu-id').addEventListener('keypress', (e) => {
        if (e.key === 'Enter') searchScore();
    });
}

async function searchScore() {
    const stuId = document.getElementById('search-score-stu-id').value;
    if (!stuId) {
        showToast('请输入学生ID', 'error');
        return;
    }

    const tbody = document.getElementById('score-tbody');
    tbody.innerHTML = '<tr><td colspan="8" class="empty-row">加载中...</td></tr>';

    try {
        const result = await ScoreAPI.getByStudentId(stuId);

        if (result.data && result.data.length > 0) {
            // 后端返回格式: [{stu_id, stu_name, stu_score: [{exam_order, score}], avg_score, max_score, min_score}]
            const scoreData = result.data[0];
            const stuScoreMap = {};
            (scoreData.stu_score || []).forEach(s => {
                stuScoreMap[`exam_${s.exam_order}`] = s.score;
            });

            tbody.innerHTML = `
                <tr>
                    <td>${scoreData.stu_id || stuId}</td>
                    <td>${scoreData.stu_name || '-'}</td>
                    <td>${stuScoreMap.exam_1 !== undefined ? stuScoreMap.exam_1 : '-'}</td>
                    <td>${stuScoreMap.exam_2 !== undefined ? stuScoreMap.exam_2 : '-'}</td>
                    <td>${stuScoreMap.exam_3 !== undefined ? stuScoreMap.exam_3 : '-'}</td>
                    <td>${stuScoreMap.exam_4 !== undefined ? stuScoreMap.exam_4 : '-'}</td>
                    <td>${stuScoreMap.exam_5 !== undefined ? stuScoreMap.exam_5 : '-'}</td>
                    <td class="action-btns">
                        <button class="action-btn edit" onclick="editScore(${scoreData.stu_id || stuId})">修改</button>
                        <button class="action-btn delete" onclick="deleteScore(${scoreData.stu_id || stuId})">删除</button>
                    </td>
                </tr>
            `;
        } else {
            tbody.innerHTML = '<tr><td colspan="8" class="empty-row">暂无成绩数据</td></tr>';
        }
    } catch (error) {
        tbody.innerHTML = `<tr><td colspan="8" class="empty-row">加载失败: ${error.message}</td></tr>`;
    }
}

function editScore(stuId) {
    document.getElementById('score-stu-id').value = stuId;
    document.getElementById('score-stu-id').disabled = true;
    document.getElementById('modal-score-title').textContent = '修改成绩';
    openModal('modal-score');
}

async function saveScore() {
    const stuId = document.getElementById('score-stu-id').value;
    const examOrder = parseInt(document.getElementById('score-exam-order').value);
    const scoreValue = document.getElementById('score-value').value;

    if (!stuId || !scoreValue) {
        showToast('请填写必填项', 'error');
        return;
    }

    const data = {
        stu_id: parseInt(stuId),
        exam_order: examOrder,
        score: parseFloat(scoreValue)
    };

    try {
        const result = await ScoreAPI.add(data);
        if (result.code === 200) {
            showToast('保存成功', 'success');
            closeModal('modal-score');
            document.getElementById('score-stu-id').disabled = false;
            searchScore();
        } else {
            showToast(result.message || '保存失败', 'error');
        }
    } catch (error) {
        showToast(error.message, 'error');
    }
}

async function deleteScore(stuId) {
    if (!confirm('确定要删除该学生的全部成绩吗？')) return;

    try {
        const result = await ScoreAPI.delete(stuId, 0);
        if (result.code === 200) {
            showToast('删除成功', 'success');
            searchScore();
        } else {
            showToast(result.message || '删除失败', 'error');
        }
    } catch (error) {
        showToast(error.message, 'error');
    }
}

// ==================== 就业管理 ====================
function initEmploymentPage() {
    document.getElementById('btn-add-employment').addEventListener('click', () => {
        document.getElementById('modal-employment-title').textContent = '添加就业信息';
        document.getElementById('form-employment').reset();
        document.getElementById('employment-update-mode').value = '';
        openModal('modal-employment');
    });

    document.getElementById('btn-search-employment').addEventListener('click', () => loadEmployment(1));
    document.getElementById('btn-reset-employment').addEventListener('click', () => {
        document.querySelectorAll('#page-employment .search-row input').forEach(el => el.value = '');
        loadEmployment(1);
    });

    document.getElementById('btn-save-employment').addEventListener('click', saveEmployment);
}

async function loadEmployment(page = 1) {
    AppState.employmentPage = page;
    const tbody = document.getElementById('employment-tbody');
    tbody.innerHTML = '<tr><td colspan="8" class="empty-row">加载中...</td></tr>';

    try {
        const params = {};

        const stuId = document.getElementById('search-emp-stu-id').value;
        const name = document.getElementById('search-emp-name').value;
        const company = document.getElementById('search-emp-company').value;
        const salary = document.getElementById('search-emp-salary').value;
        const classId = document.getElementById('search-emp-class-id').value;
        const className = document.getElementById('search-emp-class-name').value;

        if (stuId) params.stu_id = stuId;
        if (name) params.name = name;
        if (company) params.company = company;
        if (salary) params.salary = salary;
        if (classId) params.class_id = classId;
        if (className) params.class_name = className;

        const result = await EmploymentAPI.query(params);

        if (result.data && result.data.length > 0) {
            tbody.innerHTML = result.data.map(emp => `
                <tr>
                    <td>${emp.stu_id}</td>
                    <td>${emp.stu_name || '-'}</td>
                    <td>${emp.company || '-'}</td>
                    <td>${emp.position || '-'}</td>
                    <td>${emp.salary ? emp.salary.toLocaleString() : '-'}</td>
                    <td>${emp.employ_open_time || emp.offer_time || '-'}</td>
                    <td>${emp.employment_duration || '-'}</td>
                    <td class="action-btns">
                        <button class="action-btn edit" onclick="editEmployment(${emp.stu_id})">编辑</button>
                        <button class="action-btn restore" onclick="restoreEmployment(${emp.stu_id})">恢复</button>
                        <button class="action-btn delete" onclick="deleteEmployment(${emp.stu_id})">删除</button>
                    </td>
                </tr>
            `).join('');

            document.getElementById('employment-pagination').innerHTML = '';
        } else {
            tbody.innerHTML = '<tr><td colspan="8" class="empty-row">暂无数据</td></tr>';
            document.getElementById('employment-pagination').innerHTML = '';
        }
    } catch (error) {
        tbody.innerHTML = `<tr><td colspan="8" class="empty-row">加载失败: ${error.message}</td></tr>`;
    }
}

function editEmployment(stuId) {
    const rows = document.querySelectorAll('#employment-tbody tr');
    let empData = null;

    rows.forEach(row => {
        if (row.cells[0].textContent == stuId) {
            empData = {
                company: row.cells[2].textContent,
                position: row.cells[3].textContent,
                salary: row.cells[4].textContent.replace(/,/g, ''),
                employ_open_time: row.cells[5].textContent
            };
        }
    });

    document.getElementById('modal-employment-title').textContent = '编辑就业信息';
    document.getElementById('employment-update-mode').value = 'update';
    document.getElementById('employment-stu-id').value = stuId;
    document.getElementById('employment-stu-id').disabled = true;
    document.getElementById('employment-company').value = empData?.company || '';
    document.getElementById('employment-position').value = empData?.position || '';
    document.getElementById('employment-salary').value = empData?.salary || '';
    document.getElementById('employment-entry-date').value = empData?.employ_open_time || '';

    openModal('modal-employment');
}

async function saveEmployment() {
    const isUpdate = document.getElementById('employment-update-mode').value === 'update';
    const entryDate = document.getElementById('employment-entry-date').value;
    const data = {
        stu_id: parseInt(document.getElementById('employment-stu-id').value),
        company: document.getElementById('employment-company').value,
        position: document.getElementById('employment-position').value || null,
        salary: parseInt(document.getElementById('employment-salary').value) || null,
        employ_open_time: entryDate || null,
        offer_time: entryDate || null  // 后端要求 offer_time >= employ_open_time
    };

    if (!data.stu_id || !data.company) {
        showToast('请填写学生ID和公司名称', 'error');
        return;
    }

    try {
        let result;
        if (isUpdate) {
            result = await EmploymentAPI.update(data);
        } else {
            result = await EmploymentAPI.add(data);
        }

        if (result.code === 200) {
            showToast(isUpdate ? '更新成功' : '添加成功', 'success');
            closeModal('modal-employment');
            document.getElementById('employment-stu-id').disabled = false;
            loadEmployment(AppState.employmentPage);
        } else {
            showToast(result.detail || '操作失败', 'error');
        }
    } catch (error) {
        showToast(error.message, 'error');
    }
}

async function deleteEmployment(stuId) {
    if (!confirm('确定要删除该就业信息吗？')) return;

    try {
        const result = await EmploymentAPI.delete(stuId);
        if (result.code === 200) {
            showToast('删除成功', 'success');
            loadEmployment(AppState.employmentPage);
        } else {
            showToast(result.detail || '删除失败', 'error');
        }
    } catch (error) {
        showToast(error.message, 'error');
    }
}

async function restoreEmployment(stuId) {
    if (!confirm('确定要恢复该就业信息吗？')) return;

    try {
        const result = await EmploymentAPI.restore(stuId);
        if (result.code === 200) {
            showToast('恢复成功', 'success');
            loadEmployment(AppState.employmentPage);
        } else {
            showToast(result.detail || '恢复失败', 'error');
        }
    } catch (error) {
        showToast(error.message, 'error');
    }
}

// ==================== 统计分析 ====================
function initStatisticsPage() {
    // 18岁以上学员
    document.getElementById('btn-query-age18').addEventListener('click', async () => {
        const classId = document.getElementById('stats-age-class').value || null;
        try {
            const result = await StatisticsAPI.getAgeOver18(classId);
            const el = document.getElementById('stats-age18-result');
            if (result.data && result.data.length > 0) {
                el.innerHTML = `<div class="stats-badge" style="margin-bottom:10px">共 ${result.count || result.data.length} 人</div>
                    <ul class="stats-list">${result.data.slice(0, 10).map(s =>
                        `<li><span>${s.name || s.stu_id}</span><span>${s.age || ''}岁</span></li>`
                    ).join('')}</ul>
                    ${result.data.length > 10 ? '<p style="color:var(--text-muted);margin-top:10px">仅显示前10条...</p>' : ''}`;
            } else {
                el.innerHTML = '<p class="hint-text">暂无数据</p>';
            }
        } catch (error) {
            showToast(error.message, 'error');
        }
    });

    // 高分统计
    document.getElementById('btn-query-score-over').addEventListener('click', async () => {
        const num = document.getElementById('stats-score-num').value || 70;
        try {
            const result = await StatisticsAPI.getScoreOver(num);
            const el = document.getElementById('stats-score-over-result');
            if (result.data && result.data.length > 0) {
                el.innerHTML = `<div class="stats-badge" style="margin-bottom:10px">共 ${result.data.length} 人</div>
                    <ul class="stats-list">${result.data.slice(0, 10).map(s =>
                        `<li><span>${s.name || s.stu_id}</span><span>${s.exam_count || ''}次</span></li>`
                    ).join('')}</ul>
                    ${result.data.length > 10 ? '<p style="color:var(--text-muted);margin-top:10px">仅显示前10条...</p>' : ''}`;
            } else {
                el.innerHTML = '<p class="hint-text">暂无数据</p>';
            }
        } catch (error) {
            showToast(error.message, 'error');
        }
    });

    // 不及格统计
    document.getElementById('btn-query-lower60').addEventListener('click', async () => {
        const n = document.getElementById('stats-lower60-n').value || 2;
        try {
            const result = await StatisticsAPI.getScoreLower60(n);
            const el = document.getElementById('stats-lower60-result');
            if (result.data && result.data.length > 0) {
                el.innerHTML = `<div class="stats-badge" style="margin-bottom:10px">共 ${result.data.length} 人</div>
                    <ul class="stats-list">${result.data.slice(0, 10).map(s =>
                        `<li><span>${s.name || s.stu_id}</span><span>${s.fail_count || ''}次</span></li>`
                    ).join('')}</ul>
                    ${result.data.length > 10 ? '<p style="color:var(--text-muted);margin-top:10px">仅显示前10条...</p>' : ''}`;
            } else {
                el.innerHTML = '<p class="hint-text">暂无数据</p>';
            }
        } catch (error) {
            showToast(error.message, 'error');
        }
    });

    // 班级平均分
    document.getElementById('btn-query-class-avg').addEventListener('click', async () => {
        const examOrder = document.getElementById('stats-exam-order').value;
        if (!examOrder) {
            showToast('请输入考试次序', 'error');
            return;
        }
        try {
            const result = await StatisticsAPI.getClassAvgScore(examOrder);
            const el = document.getElementById('stats-class-avg-result');
            if (result.data && result.data.length > 0) {
                el.innerHTML = `<ul class="stats-list">${result.data.map(s =>
                    `<li><span>班级${s.class_id}</span><span>${s.avg_score || '-'}分</span></li>`
                ).join('')}</ul>`;
            } else {
                el.innerHTML = '<p class="hint-text">暂无数据</p>';
            }
        } catch (error) {
            showToast(error.message, 'error');
        }
    });

    // 班级人数
    document.getElementById('btn-query-stu-count').addEventListener('click', async () => {
        const classId = document.getElementById('stats-stu-count-class').value;
        if (!classId) {
            showToast('请选择班级', 'error');
            return;
        }
        try {
            const result = await StatisticsAPI.getStuCount(classId);
            const el = document.getElementById('stats-stu-count-result');
            if (result.data) {
                el.innerHTML = `<div style="text-align:center">
                    <div style="font-size:48px;font-weight:bold;color:var(--primary-color)">${result.data.total || result.data.count || 0}</div>
                    <div style="color:var(--text-secondary)">班级总人数</div>
                    <div style="margin-top:16px">
                        <span style="color:var(--info-color)">男: ${result.data.male || 0}</span>
                        <span style="margin-left:20px;color:var(--danger-color)">女: ${result.data.female || 0}</span>
                    </div>
                </div>`;
            } else {
                el.innerHTML = '<p class="hint-text">暂无数据</p>';
            }
        } catch (error) {
            showToast(error.message, 'error');
        }
    });

    // 薪资排名
    document.getElementById('btn-query-salary').addEventListener('click', async () => {
        const rank = document.getElementById('stats-salary-rank').value;
        const ranking = document.getElementById('stats-salary-ranking').value || null;
        try {
            const result = await StatisticsAPI.getSalaryRank(rank, ranking);
            const el = document.getElementById('stats-salary-result');
            if (result.data && result.data.length > 0) {
                el.innerHTML = `<ul class="stats-list">${result.data.slice(0, 10).map((s, i) =>
                    `<li><span>#${i+1} ${s.name || s.stu_id}</span><span>${s.salary ? s.salary.toLocaleString() + '元' : '-'}</span></li>`
                ).join('')}</ul>`;
            } else {
                el.innerHTML = '<p class="hint-text">暂无数据</p>';
            }
        } catch (error) {
            showToast(error.message, 'error');
        }
    });

    // 就业时长
    document.getElementById('btn-query-emp-time').addEventListener('click', async () => {
        const rank = document.getElementById('stats-emp-time-rank').value;
        try {
            const result = await StatisticsAPI.getEmpTime({ rank });
            const el = document.getElementById('stats-emp-time-result');
            if (result.data && result.data.length > 0) {
                el.innerHTML = `<ul class="stats-list">${result.data.slice(0, 10).map(s =>
                    `<li><span>${s.name || s.stu_id}</span><span>${s.duration || s.employment_duration || '-'}个月</span></li>`
                ).join('')}</ul>`;
            } else {
                el.innerHTML = '<p class="hint-text">暂无数据</p>';
            }
        } catch (error) {
            showToast(error.message, 'error');
        }
    });

    // 班级平均就业时长
    document.getElementById('btn-query-class-emp').addEventListener('click', async () => {
        const classId = document.getElementById('stats-class-emp-class').value || null;
        try {
            const result = await StatisticsAPI.getClassEmpTime(classId);
            const el = document.getElementById('stats-class-emp-result');
            if (result.data && result.data.length > 0) {
                el.innerHTML = `<ul class="stats-list">${result.data.map(s =>
                    `<li><span>班级${s.class_id || classId || '-'}</span><span>${s.avg_duration || '-'}个月</span></li>`
                ).join('')}</ul>`;
            } else {
                el.innerHTML = '<p class="hint-text">暂无数据</p>';
            }
        } catch (error) {
            showToast(error.message, 'error');
        }
    });
}

async function loadClassListForStats() {
    const selects = [
        'stats-age-class',
        'stats-stu-count-class',
        'stats-class-emp-class'
    ];

    try {
        const result = await ClassAPI.query({ limit: 1000 });
        if (result.data) {
            const options = result.data.map(cls =>
                `<option value="${cls.class_id}">${cls.class_name}</option>`
            ).join('');

            selects.forEach(id => {
                const select = document.getElementById(id);
                select.innerHTML = `<option value="">全学部</option>` + options;
            });

            // 同步到其他选择器
            document.getElementById('stats-stu-count-class').innerHTML = '<option value="">选择班级</option>' + options;
            document.getElementById('stats-class-emp-class').innerHTML = '<option value="">全学部</option>' + options;
        }
    } catch (error) {
        console.error('加载班级列表失败:', error);
    }
}

// ==================== API Key 管理 ====================
function initApiKeyPage() {
    // 打开 API Key 弹窗
    const btnApiKey = document.getElementById('btn-api-key');
    const btnGenerate = document.getElementById('btn-generate-api-key');
    const btnCopy = document.getElementById('btn-copy-api-key');

    if (btnApiKey) {
        btnApiKey.addEventListener('click', async () => {
            // 清空之前的数据
            document.getElementById('api-key-value').value = '';
            document.getElementById('api-key-role').textContent = '-';
            document.getElementById('api-key-role').className = 'api-key-role';

            openModal('modal-api-key');

            // 检查本地存储是否有保存的 API Key
            const savedApiKey = ApiKeyManager.get();
            if (savedApiKey) {
                document.getElementById('api-key-value').value = savedApiKey.key;
                document.getElementById('api-key-role').textContent =
                    savedApiKey.role === 'teacher' ? '老师（完整权限）' : '学生（受限权限）';
                document.getElementById('api-key-role').className = 'api-key-role role-' + savedApiKey.role;
            }
        });
    }

    if (btnGenerate) {
        btnGenerate.addEventListener('click', async () => {
            const apiKeyValue = document.getElementById('api-key-value');
            const apiKeyRole = document.getElementById('api-key-role');

            btnGenerate.disabled = true;
            btnGenerate.textContent = '生成中...';

            try {
                const result = await AuthAPI.getApiKey();
                if (result.code === 200) {
                    apiKeyValue.value = result.api_key;

                    const role = result.data?.role || 'student';
                    apiKeyRole.textContent = role === 'teacher' ? '老师（完整权限）' : '学生（受限权限）';
                    apiKeyRole.className = 'api-key-role role-' + role;

                    // 保存到本地存储
                    ApiKeyManager.save(result.api_key, role);

                    showToast('API Key 生成成功', 'success');
                } else {
                    showToast(result.message || '生成失败', 'error');
                }
            } catch (error) {
                showToast(error.message, 'error');
            } finally {
                btnGenerate.disabled = false;
                btnGenerate.textContent = '生成 API Key';
            }
        });
    }

    if (btnCopy) {
        btnCopy.addEventListener('click', () => {
            const apiKeyValue = document.getElementById('api-key-value').value;
            if (!apiKeyValue) {
                showToast('请先生成 API Key', 'warning');
                return;
            }

            navigator.clipboard.writeText(apiKeyValue).then(() => {
                showToast('已复制到剪贴板', 'success');
            }).catch(() => {
                // 降级方案
                const textarea = document.createElement('textarea');
                textarea.value = apiKeyValue;
                document.body.appendChild(textarea);
                textarea.select();
                document.execCommand('copy');
                document.body.removeChild(textarea);
                showToast('已复制到剪贴板', 'success');
            });
        });
    }
}

// API Key 管理器
const ApiKeyManager = {
    API_KEY: 'student_system_api_key',
    API_ROLE: 'student_system_api_role',

    save(key, role) {
        localStorage.setItem(this.API_KEY, key);
        localStorage.setItem(this.API_ROLE, role);
    },

    get() {
        const key = localStorage.getItem(this.API_KEY);
        const role = localStorage.getItem(this.API_ROLE);
        return key ? { key, role } : null;
    },

    remove() {
        localStorage.removeItem(this.API_KEY);
        localStorage.removeItem(this.API_ROLE);
    }
};

// ==================== RAG知识库问答 ====================
let ragIsLoading = false;

function initRAGPage() {
    const sendBtn = document.getElementById('rag-send-btn');
    const inputArea = document.getElementById('rag-input');
    const clearBtn = document.getElementById('btn-clear-rag');

    sendBtn.addEventListener('click', sendRAGQuestion);
    inputArea.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendRAGQuestion();
        }
    });

    clearBtn.addEventListener('click', () => {
        const chatBox = document.getElementById('rag-chat-box');
        chatBox.innerHTML = `
            <div class="ai-message ai-welcome">
                <div class="ai-avatar">RAG</div>
                <div class="ai-content">
                    <p>您好！我是知识库问答助手，基于《三国演义》知识库为您提供准确解答。</p>
                    <p>我会从知识库中检索相关文档和问答对，为您提供有依据的回答。</p>
                    <ul>
                        <li>支持基于文档切片的语义检索</li>
                        <li>支持基于问答对的参考匹配</li>
                        <li>回答附带引用来源</li>
                    </ul>
                </div>
            </div>
        `;
    });
}

function setRAGQuestion(question) {
    document.getElementById('rag-input').value = question;
    sendRAGQuestion();
}

async function sendRAGQuestion() {
    if (ragIsLoading) return;

    const inputArea = document.getElementById('rag-input');
    const question = inputArea.value.trim();
    const chatBox = document.getElementById('rag-chat-box');
    const sendBtn = document.getElementById('rag-send-btn');

    if (!question) {
        showToast('请输入问题', 'warning');
        return;
    }

    const topKChunks = parseInt(document.getElementById('rag-top-k-chunks').value) || 3;
    const topKQa = parseInt(document.getElementById('rag-top-k-qa').value) || 2;

    // 添加用户消息
    addRAGMessage('user', question);
    inputArea.value = '';

    // 添加加载提示
    const loadingDiv = document.createElement('div');
    loadingDiv.className = 'ai-message ai-assistant';
    loadingDiv.id = 'rag-loading';
    loadingDiv.innerHTML = `
        <div class="ai-avatar">RAG</div>
        <div class="ai-content">
            <div class="loading">正在检索知识库并生成回答...</div>
        </div>
    `;
    chatBox.appendChild(loadingDiv);
    chatBox.scrollTop = chatBox.scrollHeight;

    ragIsLoading = true;
    sendBtn.disabled = true;
    inputArea.disabled = true;

    try {
        const result = await AIAPI.ragAsk(question, topKChunks, topKQa);

        // 移除加载提示
        const loadingEl = document.getElementById('rag-loading');
        if (loadingEl) loadingEl.remove();

        // 构建回答消息
        const msgDiv = document.createElement('div');
        msgDiv.className = 'ai-message ai-assistant';
        msgDiv.innerHTML = `
            <div class="ai-avatar">RAG</div>
            <div class="ai-content">
                <div class="rag-answer">${formatRAGAnswer(result.answer)}</div>
                ${renderRAGReferences(result.references, result.chunks_count, result.qa_pairs_count)}
            </div>
        `;
        chatBox.appendChild(msgDiv);
    } catch (error) {
        const loadingEl = document.getElementById('rag-loading');
        if (loadingEl) loadingEl.remove();

        const msgDiv = document.createElement('div');
        msgDiv.className = 'ai-message ai-assistant';
        msgDiv.innerHTML = `
            <div class="ai-avatar">RAG</div>
            <div class="ai-content">
                <p style="color:var(--danger-color)">${error.message}</p>
            </div>
        `;
        chatBox.appendChild(msgDiv);
    } finally {
        ragIsLoading = false;
        sendBtn.disabled = false;
        inputArea.disabled = false;
        chatBox.scrollTop = chatBox.scrollHeight;
    }
}

function addRAGMessage(role, content) {
    const chatBox = document.getElementById('rag-chat-box');
    const msgDiv = document.createElement('div');
    msgDiv.className = `ai-message ai-${role}`;
    msgDiv.innerHTML = `
        <div class="ai-avatar">${role === 'user' ? '我' : 'RAG'}</div>
        <div class="ai-content">
            <p>${content.replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/\n/g, '<br>')}</p>
        </div>
    `;
    chatBox.appendChild(msgDiv);
    chatBox.scrollTop = chatBox.scrollHeight;
}

function formatRAGAnswer(text) {
    if (!text) return '';
    return text
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/\n/g, '<br>');
}

function renderRAGReferences(references, chunksCount, qaPairsCount) {
    if (!references || references.length === 0) return '';

    let html = `<div class="rag-references">
        <div class="rag-refs-header" onclick="this.parentElement.classList.toggle('collapsed')">
            <span>引用来源（${chunksCount} 个文档切片，${qaPairsCount} 个问答对）</span>
            <span class="rag-refs-toggle">展开/收起</span>
        </div>
        <div class="rag-refs-body">`;

    references.forEach((ref, index) => {
        if (ref.type === 'document') {
            html += `<div class="rag-ref-item rag-ref-doc">
                <div class="rag-ref-label">文档切片 #${index + 1}</div>
                <div class="rag-ref-title">${escapeHtml(ref.title || '无标题')}</div>
                <div class="rag-ref-content">${escapeHtml(ref.content || '')}</div>
                ${ref.source ? `<div class="rag-ref-source">来源：${escapeHtml(ref.source)}</div>` : ''}
            </div>`;
        } else if (ref.type === 'qa_pair') {
            html += `<div class="rag-ref-item rag-ref-qa">
                <div class="rag-ref-label">问答对 #${index + 1}</div>
                <div class="rag-ref-qa-q">问：${escapeHtml(ref.question || '')}</div>
                <div class="rag-ref-qa-a">答：${escapeHtml(ref.answer || '')}</div>
                ${ref.reasoning ? `<div class="rag-ref-qa-r">推理：${escapeHtml(ref.reasoning)}</div>` : ''}
            </div>`;
        }
    });

    html += '</div></div>';
    return html;
}

// ==================== 数据查询页面 ====================
let text2sqlCurrentPage = 1;
let text2sqlTotalPages = 1;
let text2sqlQuestion = '';

function initText2SQLPage() {
    // 绑定查询按钮
    const sqlBtn = document.getElementById('text2sql-btn');
    const sqlInput = document.getElementById('text2sql-input');
    const clearBtn = document.getElementById('btn-clear-sql');

    sqlBtn.addEventListener('click', executeText2SQL);
    sqlInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            executeText2SQL();
        }
    });

    // 清空按钮
    clearBtn.addEventListener('click', () => {
        document.getElementById('text2sql-input').value = '';
        document.getElementById('text2sql-result').innerHTML = '<div class="result-placeholder">查询结果将显示在这里</div>';
        document.getElementById('text2sql-pagination').innerHTML = '';
        text2sqlQuestion = '';
        text2sqlCurrentPage = 1;
        text2sqlTotalPages = 1;
    });
}

function setSQLQuestion(question) {
    document.getElementById('text2sql-input').value = question;
    executeText2SQL();
}

async function executeText2SQL() {
    const question = document.getElementById('text2sql-input').value.trim();
    if (!question) {
        showToast('请输入查询问题', 'error');
        return;
    }

    text2sqlQuestion = question;
    text2sqlCurrentPage = 1;
    await fetchText2SQLResult();
}

async function fetchText2SQLResult() {
    const resultDiv = document.getElementById('text2sql-result');
    const paginationDiv = document.getElementById('text2sql-pagination');

    resultDiv.innerHTML = '<div class="loading">正在查询...</div>';
    paginationDiv.innerHTML = '';

    try {
        const result = await AIAPI.text2sql(text2sqlQuestion, text2sqlCurrentPage, 20);

        if (result.code === 200 && result.data) {
            const { data, total, page, page_size, total_pages } = result.data;
            text2sqlTotalPages = total_pages;

            if (data.length === 0) {
                resultDiv.innerHTML = '<div class="result-placeholder">没有查询到数据</div>';
                return;
            }

            // 渲染表格
            const columns = Object.keys(data[0]);
            let html = '<table><thead><tr>';
            columns.forEach(col => {
                html += `<th>${escapeHtml(col)}</th>`;
            });
            html += '</tr></thead><tbody>';
            data.forEach(row => {
                html += '<tr>';
                columns.forEach(col => {
                    const value = row[col] ?? '';
                    html += `<td>${escapeHtml(String(value))}</td>`;
                });
                html += '</tr>';
            });
            html += '</tbody></table>';
            resultDiv.innerHTML = html;

            // 渲染分页
            if (total_pages > 1) {
                renderText2SQLPagination(total, page, page_size, total_pages);
            }
        } else {
            resultDiv.innerHTML = `<div class="result-placeholder" style="color:var(--danger-color)">${result.message || '查询失败'}</div>`;
        }
    } catch (error) {
        resultDiv.innerHTML = `<div class="result-placeholder" style="color:var(--danger-color)">${error.message}</div>`;
    }
}

function renderText2SQLPagination(total, page, page_size, total_pages) {
    const paginationDiv = document.getElementById('text2sql-pagination');
    let html = `<span class="page-info">共 ${total} 条，第 ${page}/${total_pages} 页</span>`;
    html += '<div class="pagination">';

    // 上一页
    html += `<button class="page-btn ${page === 1 ? 'disabled' : ''}" onclick="text2sqlGoPage(${page - 1})" ${page === 1 ? 'disabled' : ''}>上一页</button>`;

    // 页码
    const maxVisible = 5;
    let start = Math.max(1, page - Math.floor(maxVisible / 2));
    let end = Math.min(total_pages, start + maxVisible - 1);
    if (end - start < maxVisible - 1) {
        start = Math.max(1, end - maxVisible + 1);
    }

    if (start > 1) {
        html += `<button class="page-btn" onclick="text2sqlGoPage(1)">1</button>`;
        if (start > 2) html += '<span class="page-ellipsis">...</span>';
    }

    for (let i = start; i <= end; i++) {
        html += `<button class="page-btn ${i === page ? 'active' : ''}" onclick="text2sqlGoPage(${i})">${i}</button>`;
    }

    if (end < total_pages) {
        if (end < total_pages - 1) html += '<span class="page-ellipsis">...</span>';
        html += `<button class="page-btn" onclick="text2sqlGoPage(${total_pages})">${total_pages}</button>`;
    }

    // 下一页
    html += `<button class="page-btn ${page === total_pages ? 'disabled' : ''}" onclick="text2sqlGoPage(${page + 1})" ${page === total_pages ? 'disabled' : ''}>下一页</button>`;
    html += '</div>';

    paginationDiv.innerHTML = html;
}

function text2sqlGoPage(page) {
    if (page < 1 || page > text2sqlTotalPages) return;
    text2sqlCurrentPage = page;
    fetchText2SQLResult();
}

// ==================== 林黛玉/教学助手页面初始化 ====================
let daiYuSessionId = null;
let daiYuLastUser = null;  // 记录上一个用户
let currentAgent = 'lin-daiyu';  // 'lin-daiyu' 或 'teaching'
let teachingSessionId = null;    // 教学助手独立 session
let daiYuChatSaved = null;       // 保存林黛玉对话 HTML（切换时用）
let teachingChatSaved = null;    // 保存教学助手对话 HTML（切换时用）

// Agent 切换按钮更新
function updateSwitchButton() {
    const switchBtn = document.getElementById('btn-agent-switch');
    const titleEl = document.getElementById('daiyu-page-title');
    if (!switchBtn || !titleEl) return;

    if (currentAgent === 'lin-daiyu') {
        switchBtn.textContent = '切换到教学助手';
        switchBtn.className = 'btn btn-outline btn-sm';
        titleEl.textContent = '黛玉吟诗';
    } else {
        switchBtn.textContent = '切换到黛玉吟诗';
        switchBtn.className = 'btn btn-primary btn-sm';
        titleEl.textContent = '教学助手';
    }
}

// 切换 Agent
function toggleAgent() {
    const chatBox = document.getElementById('daiyu-chat-box');
    const inputArea = document.getElementById('daiyu-input');
    const sendBtn = document.getElementById('daiyu-send-btn');

    // 保存当前对话 HTML
    if (currentAgent === 'lin-daiyu') {
        daiYuChatSaved = chatBox.innerHTML;
        currentAgent = 'teaching';
        // 恢复教学助手对话或显示欢迎消息
        if (teachingChatSaved) {
            chatBox.innerHTML = teachingChatSaved;
        } else {
            chatBox.innerHTML = `
                <div class="daiyu-message daiyu-welcome">
                    <div class="daiyu-avatar">教</div>
                    <div class="daiyu-content">
                        <p>您好！我是<b>智能教学助手</b>，专注于辅助您的教学工作。</p>
                        <p>我可以帮您：</p>
                        <ul>
                            <li><b>备课支持</b>：教案设计、PPT大纲、课堂案例</li>
                            <li><b>资源生成</b>：练习题、互动游戏、板书设计</li>
                            <li><b>学情分析</b>：学生数据查询、班级统计</li>
                            <li><b>行政辅助</b>：家长信、班级通知、期末评语</li>
                            <li><b>批量导入</b>：上传Excel/CSV表格批量导入学生/成绩/就业数据</li>
                        </ul>
                        <p>请告诉我您的教学需求吧！</p>
                    </div>
                </div>`;
        }
        if (inputArea) inputArea.placeholder = '请输入教学问题，或上传文件...';
        if (sendBtn) sendBtn.textContent = '发送';
    } else {
        teachingChatSaved = chatBox.innerHTML;
        currentAgent = 'lin-daiyu';
        // 恢复林黛玉对话
        if (daiYuChatSaved) {
            chatBox.innerHTML = daiYuChatSaved;
        } else {
            chatBox.innerHTML = `
                <div class="daiyu-message daiyu-welcome">
                    <div class="daiyu-avatar">黛玉</div>
                    <div class="daiyu-content">
                        <p><b>这位同学，你来了。</b></p>
                        <p>颦儿这厢有礼了。你想与我说些什么？</p>
                    </div>
                </div>`;
        }
        if (inputArea) inputArea.placeholder = '与颦儿说些什么...';
        if (sendBtn) sendBtn.textContent = '吟诵';
    }

    updateSwitchButton();
    if (chatBox) chatBox.scrollTop = chatBox.scrollHeight;
}

function initLinDaiyuPage() {
    const switchBtn = document.getElementById('btn-agent-switch');
    if (switchBtn) {
        updateSwitchButton();
        switchBtn.addEventListener('click', toggleAgent);
    }

    const sendBtn = document.getElementById('daiyu-send-btn');
    const inputArea = document.getElementById('daiyu-input');
    const chatBox = document.getElementById('daiyu-chat-box');
    const newSessionBtn = document.getElementById('btn-new-daiyu-session');

    // 查找或创建工具栏容器
    let toolBar = document.getElementById('daiyu-toolbar');
    if (!toolBar) {
        toolBar = document.createElement('div');
        toolBar.id = 'daiyu-toolbar';
        toolBar.className = 'daiyu-toolbar';
        inputArea.parentNode.insertBefore(toolBar, inputArea.nextSibling);
    }

    // 查找或创建文件预览容器
    let filePreview = document.getElementById('daiyu-file-preview');
    if (!filePreview) {
        filePreview = document.createElement('div');
        filePreview.id = 'daiyu-file-preview';
        filePreview.className = 'daiyu-file-preview';
        toolBar.parentNode.insertBefore(filePreview, toolBar.nextSibling);
    }

    // 创建隐藏的文件输入框
    let fileInput = document.getElementById('daiyu-file-input');
    if (!fileInput) {
        fileInput = document.createElement('input');
        fileInput.type = 'file';
        fileInput.id = 'daiyu-file-input';
        fileInput.multiple = true;
        fileInput.accept = 'image/*,video/*,audio/*,.pdf,.doc,.docx,.txt,.md';
        fileInput.style.display = 'none';
        document.body.appendChild(fileInput);
    }

    // 当前选中的文件列表
    let selectedFiles = [];

    // 语音录制状态
    let mediaRecorder = null;
    let audioChunks = [];
    let isRecording = false;

    const currentUser = TokenManager.getUser();

    // 检查用户是否变化，变化则重置会话
    if (daiYuLastUser !== null && daiYuLastUser !== currentUser) {
        daiYuSessionId = null;
        daiYuLastUser = currentUser;
        const welcomeMsg = chatBox.querySelector('.daiyu-welcome');
        chatBox.innerHTML = '';
        if (welcomeMsg) chatBox.appendChild(welcomeMsg);
    } else if (daiYuLastUser === null) {
        daiYuLastUser = currentUser;
    }

    let isGenerating = false;

    // 渲染工具栏
    function renderToolbar() {
        toolBar.innerHTML = `
            <button class="tool-btn" id="daiyu-upload-btn" title="上传文件">
                <svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor">
                    <path d="M19.35 10.04C18.67 6.59 15.64 4 12 4 9.11 4 6.6 5.64 5.35 8.04 2.34 8.36 0 10.91 0 14c0 3.31 2.69 6 6 6h13c2.76 0 5-2.24 5-5 0-2.64-2.05-4.78-4.65-4.96zM14 13v4h-4v-4H7l5-5 5 5h-3z"/>
                </svg>
            </button>
            <button class="tool-btn ${isRecording ? 'recording' : ''}" id="daiyu-record-btn" title="语音输入">
                <svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor">
                    <path d="M12 14c1.66 0 2.99-1.34 2.99-3L15 5c0-1.66-1.34-3-3-3S9 3.34 9 5v6c0 1.66 1.34 3 3 3zm5.3-3c0 3-2.54 5.1-5.3 5.1S6.7 14 6.7 11H5c0 3.41 2.72 6.23 6 6.72V21h2v-3.28c3.28-.48 6-3.3 6-6.72h-1.7z"/>
                </svg>
            </button>
            <span class="tool-hint">支持上传图片、视频、音频、文档</span>
        `;

        // 绑定事件
        document.getElementById('daiyu-upload-btn').addEventListener('click', () => {
            fileInput.click();
        });

        document.getElementById('daiyu-record-btn').addEventListener('click', toggleRecording);
    }

    // 文件选择处理
    fileInput.addEventListener('change', (e) => {
        handleFiles(e.target.files);
        fileInput.value = '';
    });

    // 处理选择的文件
    function handleFiles(files) {
        if (!files || files.length === 0) return;

        for (let file of files) {
            // 验证文件大小
            const maxSizes = {
                'image': 10 * 1024 * 1024,
                'video': 100 * 1024 * 1024,
                'audio': 50 * 1024 * 1024,
                'default': 20 * 1024 * 1024
            };

            let maxSize = maxSizes.default;
            if (file.type.startsWith('image/')) maxSize = maxSizes.image;
            else if (file.type.startsWith('video/')) maxSize = maxSizes.video;
            else if (file.type.startsWith('audio/')) maxSize = maxSizes.audio;

            if (file.size > maxSize) {
                showToast(`文件 ${file.name} 超过大小限制`, 'warning');
                continue;
            }

            selectedFiles.push(file);
        }

        renderFilePreview();
    }

    // 渲染文件预览
    function renderFilePreview() {
        if (selectedFiles.length === 0) {
            filePreview.style.display = 'none';
            filePreview.innerHTML = '';
            return;
        }

        filePreview.style.display = 'flex';
        let html = '<span class="preview-label">已选择文件：</span>';

        selectedFiles.forEach((file, index) => {
            let icon = '📄';
            if (file.type.startsWith('image/')) icon = '🖼️';
            else if (file.type.startsWith('video/')) icon = '🎬';
            else if (file.type.startsWith('audio/')) icon = '🎵';

            html += `
                <div class="preview-item" data-index="${index}">
                    <span class="preview-icon">${icon}</span>
                    <span class="preview-name" title="${file.name}">${file.name.substring(0, 15)}${file.name.length > 15 ? '...' : ''}</span>
                    <span class="preview-remove" onclick="window._removeDaiyuFile(${index})">×</span>
                </div>
            `;
        });

        filePreview.innerHTML = html;
    }

    // 移除文件
    window._removeDaiyuFile = function(index) {
        selectedFiles.splice(index, 1);
        renderFilePreview();
    };

    // 切换录音状态
    async function toggleRecording() {
        const recordBtn = document.getElementById('daiyu-record-btn');

        if (isRecording) {
            stopRecording();
        } else {
            try {
                const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
                mediaRecorder = new MediaRecorder(stream);
                audioChunks = [];

                mediaRecorder.ondataavailable = (e) => {
                    audioChunks.push(e.data);
                };

                mediaRecorder.onstop = async () => {
                    const audioBlob = new Blob(audioChunks, { type: 'audio/wav' });

                    // 转换为Base64
                    const reader = new FileReader();
                    reader.onloadend = async () => {
                        const base64 = reader.result.split(',')[1];

                        // 调用语音识别
                        try {
                            showToast('正在识别语音...', 'info');
                            const result = await LinDaiyuAPI.realtimeSpeechToText(base64, 'wav');

                            if (result.success) {
                                // 将识别的文字添加到输入框
                                const currentText = inputArea.value.trim();
                                if (currentText) {
                                    inputArea.value = currentText + ' ' + result.content;
                                } else {
                                    inputArea.value = result.content;
                                }
                                showToast('语音识别成功', 'success');
                            } else {
                                showToast('语音识别失败: ' + result.error, 'error');
                            }
                        } catch (error) {
                            showToast('语音识别出错', 'error');
                        }
                    };
                    reader.readAsDataURL(audioBlob);

                    // 关闭流
                    stream.getTracks().forEach(track => track.stop());
                };

                mediaRecorder.start();
                isRecording = true;
                recordBtn.classList.add('recording');
                showToast('开始录音，点击结束', 'info');

            } catch (error) {
                showToast('无法访问麦克风，请检查权限', 'error');
            }
        }
    }

    function stopRecording() {
        if (mediaRecorder && isRecording) {
            mediaRecorder.stop();
            isRecording = false;
            document.getElementById('daiyu-record-btn').classList.remove('recording');
        }
    }

    async function sendMessage() {
        if (isGenerating) return;

        const message = inputArea.value.trim();
        if (!message && selectedFiles.length === 0) {
            showToast('请输入内容或上传文件', 'warning');
            return;
        }

        // 如果有文件，使用多媒体接口
        const hasMedia = selectedFiles.length > 0 || isRecording;
        // 保存文件引用（避免后续被清空）
        const filesToUpload = selectedFiles.slice();

        // 添加用户消息（带文件信息）
        let displayMessage = message;
        if (selectedFiles.length > 0) {
            const fileNames = selectedFiles.map(f => f.name).join(', ');
            displayMessage = message || '';
            addDaiyuMessage('user', displayMessage, selectedFiles);
        } else {
            addDaiyuMessage('user', message);
        }

        inputArea.value = '';
        selectedFiles = [];
        renderFilePreview();

        // 创建黛玉回复区域
        const daiYuMsg = createDaiyuMessageElement();
        const contentDiv = daiYuMsg.querySelector('.daiyu-content');
        const loadingText = currentAgent === 'teaching' ? '教学助手正在思考...' : '颦儿正在思索...';
        contentDiv.innerHTML = `<div class="loading">${loadingText}</div>`;

        chatBox.appendChild(daiYuMsg);
        chatBox.scrollTop = chatBox.scrollHeight;

        isGenerating = true;
        sendBtn.disabled = true;
        inputArea.disabled = true;

        try {
            let replyHtml;

            if (currentAgent === 'teaching') {
                // === 教学助手模式 ===
                let result;
                if (hasMedia) {
                    result = await TeachingAPI.chatWithMedia(
                        message || '', filesToUpload, teachingSessionId
                    );
                } else {
                    result = await TeachingAPI.chat(message, teachingSessionId);
                }

                replyHtml = result.content
                    .replace(/&/g, '&amp;')
                    .replace(/</g, '&lt;')
                    .replace(/>/g, '&gt;')
                    .replace(/\n/g, '<br>');

                // 显示工具调用标签
                if (result.tool_calls && result.tool_calls.length > 0) {
                    replyHtml += '<div class="daiyu-tools" style="margin-top:8px;opacity:0.7;font-size:12px;">';
                    replyHtml += '工具调用：' + result.tool_calls.map(t => `<span style="background:#e6f7ff;padding:2px 6px;border-radius:3px;margin:0 2px;">${escapeHtml(t)}</span>`).join('');
                    replyHtml += '</div>';
                }

                // 显示解析文件信息
                if (result.parsed_files && result.parsed_files.length > 0) {
                    result.parsed_files.forEach(pf => {
                        if (pf.success && pf.preview_md) {
                            replyHtml += '<div style="margin-top:8px;"><b>文件预览：</b><pre style="background:#f5f5f5;padding:8px;overflow-x:auto;font-size:12px;white-space:pre-wrap;">' + escapeHtml(pf.preview_md) + '</pre></div>';
                        }
                    });
                }

                // 显示可下载的生成文件
                if (result.download_files && result.download_files.length > 0) {
                    replyHtml += '<div class="daiyu-downloads" style="margin-top:12px;padding:12px;background:#f0f7ff;border-radius:8px;border:1px solid #d0e3f7;">';
                    replyHtml += '<div style="font-weight:600;margin-bottom:8px;font-size:14px;">下载生成的文件：</div>';
                    result.download_files.forEach(df => {
                        const safeFileId = escapeHtml(df.file_id);
                        const safeFilename = escapeHtml(df.filename);
                        replyHtml += `<button class="download-file-btn" data-file-id="${safeFileId}" data-filename="${safeFilename}" style="display:inline-block;margin:4px;padding:8px 14px;background:#4A90D9;color:#fff;border:none;border-radius:6px;cursor:pointer;font-size:13px;">${safeFilename}</button>`;
                    });
                    replyHtml += '</div>';
                }

            } else {
                // === 林黛玉模式 ===
                let result;
                if (hasMedia) {
                    result = await LinDaiyuAPI.chatWithMedia(
                        message || '', filesToUpload, daiYuSessionId
                    );
                } else {
                    result = await LinDaiyuAPI.chat(message, daiYuSessionId);
                }

                replyHtml = result.content
                    .replace(/&/g, '&amp;')
                    .replace(/</g, '&lt;')
                    .replace(/>/g, '&gt;')
                    .replace(/\n/g, '<br>');

                // 如果有生成的图片，添加到回复中
                if (result.images && result.images.length > 0) {
                    replyHtml += '<div class="daiyu-images">';
                    result.images.forEach(img => {
                        replyHtml += `
                            <div class="daiyu-image-item">
                                <img src="${img.url}" alt="图片"
                                     onclick="window.open('${img.url}', '_blank')"
                                     title="点击查看大图">
                            </div>
                        `;
                    });
                    replyHtml += '</div>';
                }
            }

            contentDiv.innerHTML = replyHtml;
            chatBox.scrollTop = chatBox.scrollHeight;

            // 绑定下载按钮事件
            contentDiv.querySelectorAll('.download-file-btn').forEach(btn => {
                btn.addEventListener('click', async () => {
                    const fileId = btn.dataset.fileId;
                    const filename = btn.dataset.filename;
                    try {
                        btn.textContent = '下载中...';
                        btn.disabled = true;
                        await TeachingAPI.downloadFile(fileId, filename);
                        btn.textContent = filename;
                        btn.disabled = false;
                        showToast('下载完成', 'success');
                    } catch (err) {
                        btn.textContent = filename;
                        btn.disabled = false;
                        showToast('下载失败: ' + err.message, 'error');
                    }
                });
            });

        } catch (error) {
            contentDiv.innerHTML = `<p style="color: #c0392b;">错误: ${escapeHtml(error.message)}</p>`;
            showToast('回复出错: ' + error.message, 'error');
        } finally {
            isGenerating = false;
            sendBtn.disabled = false;
            inputArea.disabled = false;
            inputArea.focus();
        }
    }

    function addDaiyuMessage(role, content, files = null) {
        const msgDiv = document.createElement('div');
        msgDiv.className = `daiyu-message ${role}`;

        let mediaHtml = '';
        if (files && files.length > 0) {
            mediaHtml = '<div class="daiyu-media-files">';
            files.forEach(file => {
                let icon = '📄';
                if (file.type.startsWith('image/')) icon = '🖼️';
                else if (file.type.startsWith('video/')) icon = '🎬';
                else if (file.type.startsWith('audio/')) icon = '🎵';

                if (file.type.startsWith('image/')) {
                    const url = URL.createObjectURL(file);
                    mediaHtml += `<div class="daiyu-media-thumb"><img src="${url}" alt="${file.name}"><span class="media-icon">${icon}</span></div>`;
                } else {
                    mediaHtml += `<div class="daiyu-media-file"><span class="media-icon">${icon}</span><span class="media-name">${file.name}</span></div>`;
                }
            });
            mediaHtml += '</div>';
        }

        msgDiv.innerHTML = `
            <div class="daiyu-avatar">
                <div class="daiyu-avatar-img">${role === 'user' ? '我' : '黛'}</div>
            </div>
            <div class="daiyu-content">
                ${content ? `<p>${content.replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/\n/g, '<br>')}</p>` : ''}
                ${mediaHtml}
            </div>
        `;
        chatBox.appendChild(msgDiv);
        chatBox.scrollTop = chatBox.scrollHeight;
    }

    function createDaiyuMessageElement() {
        const msgDiv = document.createElement('div');
        msgDiv.className = 'daiyu-message assistant';
        const avatarChar = currentAgent === 'teaching' ? '教' : '黛';
        msgDiv.innerHTML = `
            <div class="daiyu-avatar">
                <div class="daiyu-avatar-img">${avatarChar}</div>
            </div>
            <div class="daiyu-content"></div>
        `;
        return msgDiv;
    }

    // 新对话按钮
    newSessionBtn.addEventListener('click', () => {
        selectedFiles = [];
        renderFilePreview();

        if (currentAgent === 'teaching') {
            teachingSessionId = null;
            teachingChatSaved = null;
            chatBox.innerHTML = `
                <div class="daiyu-message daiyu-welcome">
                    <div class="daiyu-avatar">教</div>
                    <div class="daiyu-content">
                        <p>您好！我是<b>智能教学助手</b>，请告诉我您的教学需求。</p>
                    </div>
                </div>`;
        } else {
            daiYuSessionId = null;
            daiYuChatSaved = null;
            chatBox.innerHTML = `
                <div class="daiyu-message daiyu-welcome">
                    <div class="daiyu-avatar">
                        <div class="daiyu-avatar-img">黛</div>
                    </div>
                    <div class="daiyu-content">
                        <p>黛玉轻声道：</p>
                        <p>"宝哥哥，你来了。"</p>
                        <p>"我这里有一本《西厢记》，不知你可曾读过？"</p>
                        <p class="daiyu-hint">她微微垂眸，似有千言万语，却又欲说还休...</p>
                    </div>
                </div>`;
        }
        showToast('已开启新对话', 'success');
    });

    sendBtn.addEventListener('click', sendMessage);

    inputArea.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });

    // 初始化工具栏
    renderToolbar();
}

// 获取工具图标
function getToolIcon(toolName) {
    const iconMap = {
        '图像生成': '🎨',
        '飞花令': '🌸',
        '对联': '📜',
        '作文点评': '✍️',
        '文学分析': '📚',
        '情绪识别': '💭'
    };
    return iconMap[toolName] || '⚙️';
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ==================== 工具函数 ====================
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `<span>${message}</span>`;
    container.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateX(100%)';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

function renderPagination(containerId, totalPages, currentPage, onPageChange) {
    const container = document.getElementById(containerId);
    if (totalPages <= 1) {
        container.innerHTML = '';
        return;
    }

    let html = '';

    // 上一页
    html += `<button class="page-btn ${currentPage === 1 ? 'disabled' : ''}" onclick="window._pageCallback(${currentPage - 1})" ${currentPage === 1 ? 'disabled' : ''}>上一页</button>`;

    // 页码
    const maxVisible = 5;
    let start = Math.max(1, currentPage - Math.floor(maxVisible / 2));
    let end = Math.min(totalPages, start + maxVisible - 1);

    if (end - start < maxVisible - 1) {
        start = Math.max(1, end - maxVisible + 1);
    }

    if (start > 1) {
        html += `<button class="page-btn" onclick="window._pageCallback(1)">1</button>`;
        if (start > 2) html += '<span style="padding:0 8px">...</span>';
    }

    for (let i = start; i <= end; i++) {
        html += `<button class="page-btn ${i === currentPage ? 'active' : ''}" onclick="window._pageCallback(${i})">${i}</button>`;
    }

    if (end < totalPages) {
        if (end < totalPages - 1) html += '<span style="padding:0 8px">...</span>';
        html += `<button class="page-btn" onclick="window._pageCallback(${totalPages})">${totalPages}</button>`;
    }

    // 下一页
    html += `<button class="page-btn ${currentPage >= totalPages ? 'disabled' : ''}" onclick="window._pageCallback(${currentPage + 1})" ${currentPage >= totalPages ? 'disabled' : ''}>下一页</button>`;

    html += `<span class="page-info">第${currentPage}/${totalPages}页</span>`;

    container.innerHTML = html;

    // 保存回调函数供按钮使用
    window._pageCallback = onPageChange;
}

async function loadClassList() {
    try {
        const result = await ClassAPI.query({ limit: 1000 });
        if (result.data) {
            AppState.classList = result.data;

            // 更新学生管理页面的班级选择
            const select = document.getElementById('search-class');
            const studentClassSelect = document.getElementById('student-class-id');

            const options = result.data.map(cls =>
                `<option value="${cls.class_id}">${cls.class_name}</option>`
            ).join('');

            if (select) {
                select.innerHTML = '<option value="">选择班级</option>' + options;
            }
            if (studentClassSelect) {
                studentClassSelect.innerHTML = '<option value="">请选择班级</option>' + options;
            }
        }
    } catch (error) {
        console.error('加载班级列表失败:', error);
    }
}

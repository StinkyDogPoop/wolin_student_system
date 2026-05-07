-- ========================================
-- 数据库修改脚本
-- ========================================

USE student_management;

-- ========================================
-- 1. 修改student表：更新姓名为随机中文名字，重新分配班级人数和性别
-- ========================================

-- 创建临时表存储中文姓氏和名字
CREATE TEMPORARY TABLE IF NOT EXISTS temp_chinese_names (
    surname VARCHAR(10),
    male_name VARCHAR(10),
    female_name VARCHAR(10)
);

-- 插入常见中文姓氏
INSERT INTO temp_chinese_names (surname) VALUES
('王'),('李'),('张'),('刘'),('陈'),('杨'),('黄'),('赵'),('吴'),('周'),
('徐'),('孙'),('马'),('朱'),('胡'),('郭'),('何'),('高'),('林'),('罗'),
('郑'),('梁'),('谢'),('宋'),('唐'),('许'),('韩'),('冯'),('邓'),('曹'),
('彭'),('曾'),('肖'),('田'),('董'),('袁'),('潘'),('于'),('蒋'),('蔡');

-- 更新男性名字
UPDATE temp_chinese_names SET male_name = 
    CASE 
        WHEN RAND() > 0.5 THEN CONCAT(CHAR(65+FLOOR(RAND()*26)), CHAR(65+FLOOR(RAND()*26))) 
        ELSE CONCAT(CHAR(65+FLOOR(RAND()*26)), CHAR(65+FLOOR(RAND()*26)), CHAR(65+FLOOR(RAND()*26)))
    END;

-- 更新女性名字
UPDATE temp_chinese_names SET female_name = 
    CASE 
        WHEN RAND() > 0.5 THEN CONCAT(CHAR(65+FLOOR(RAND()*26)), CHAR(65+FLOOR(RAND()*26))) 
        ELSE CONCAT(CHAR(65+FLOOR(RAND()*26)), CHAR(65+FLOOR(RAND()*26)), CHAR(65+FLOOR(RAND()*26)))
    END;

-- 重置student表，重新插入数据
TRUNCATE TABLE student;

-- 为每个班级生成15-25个学生
SET @stu_id = 1;

-- 班级1
SET @class_size = 15 + FLOOR(RAND()*11);
SET @i = 1;
WHILE @i <= @class_size DO
    SET @surname = (SELECT surname FROM temp_chinese_names ORDER BY RAND() LIMIT 1);
    SET @gender = IF(RAND() > 0.5, '男', '女');
    SET @name = CONCAT(@surname, IF(@gender = '男', 
        (SELECT male_name FROM temp_chinese_names ORDER BY RAND() LIMIT 1), 
        (SELECT female_name FROM temp_chinese_names ORDER BY RAND() LIMIT 1)));
    SET @age = 20 + FLOOR(RAND()*10);
    SET @advisor_id = 19 + FLOOR(RAND()*5); -- 顾问ID 19-23
    
    INSERT INTO student (stu_id, class_id, name, origin, graduate_school, major, enroll_time, graduate_time, education, advisor_id, age, gender)
    VALUES (@stu_id, 1, @name, '北京', '北京大学', '计算机', '2025-06-01', '2025-09-01', '本科', @advisor_id, @age, @gender);
    
    SET @stu_id = @stu_id + 1;
    SET @i = @i + 1;
END WHILE;

-- 班级2
SET @class_size = 15 + FLOOR(RAND()*11);
SET @i = 1;
WHILE @i <= @class_size DO
    SET @surname = (SELECT surname FROM temp_chinese_names ORDER BY RAND() LIMIT 1);
    SET @gender = IF(RAND() > 0.5, '男', '女');
    SET @name = CONCAT(@surname, IF(@gender = '男', 
        (SELECT male_name FROM temp_chinese_names ORDER BY RAND() LIMIT 1), 
        (SELECT female_name FROM temp_chinese_names ORDER BY RAND() LIMIT 1)));
    SET @age = 20 + FLOOR(RAND()*10);
    SET @advisor_id = 19 + FLOOR(RAND()*5);
    
    INSERT INTO student (stu_id, class_id, name, origin, graduate_school, major, enroll_time, graduate_time, education, advisor_id, age, gender)
    VALUES (@stu_id, 2, @name, '上海', '复旦大学', '软件工程', '2025-06-08', '2025-09-08', '本科', @advisor_id, @age, @gender);
    
    SET @stu_id = @stu_id + 1;
    SET @i = @i + 1;
END WHILE;

-- 班级3
SET @class_size = 15 + FLOOR(RAND()*11);
SET @i = 1;
WHILE @i <= @class_size DO
    SET @surname = (SELECT surname FROM temp_chinese_names ORDER BY RAND() LIMIT 1);
    SET @gender = IF(RAND() > 0.5, '男', '女');
    SET @name = CONCAT(@surname, IF(@gender = '男', 
        (SELECT male_name FROM temp_chinese_names ORDER BY RAND() LIMIT 1), 
        (SELECT female_name FROM temp_chinese_names ORDER BY RAND() LIMIT 1)));
    SET @age = 20 + FLOOR(RAND()*10);
    SET @advisor_id = 19 + FLOOR(RAND()*5);
    
    INSERT INTO student (stu_id, class_id, name, origin, graduate_school, major, enroll_time, graduate_time, education, advisor_id, age, gender)
    VALUES (@stu_id, 3, @name, '广东', '中山大学', '人工智能', '2025-06-15', '2025-09-15', '本科', @advisor_id, @age, @gender);
    
    SET @stu_id = @stu_id + 1;
    SET @i = @i + 1;
END WHILE;

-- 班级4
SET @class_size = 15 + FLOOR(RAND()*11);
SET @i = 1;
WHILE @i <= @class_size DO
    SET @surname = (SELECT surname FROM temp_chinese_names ORDER BY RAND() LIMIT 1);
    SET @gender = IF(RAND() > 0.5, '男', '女');
    SET @name = CONCAT(@surname, IF(@gender = '男', 
        (SELECT male_name FROM temp_chinese_names ORDER BY RAND() LIMIT 1), 
        (SELECT female_name FROM temp_chinese_names ORDER BY RAND() LIMIT 1)));
    SET @age = 20 + FLOOR(RAND()*10);
    SET @advisor_id = 19 + FLOOR(RAND()*5);
    
    INSERT INTO student (stu_id, class_id, name, origin, graduate_school, major, enroll_time, graduate_time, education, advisor_id, age, gender)
    VALUES (@stu_id, 4, @name, '江苏', '南京大学', '数据科学', '2025-06-22', '2025-09-22', '本科', @advisor_id, @age, @gender);
    
    SET @stu_id = @stu_id + 1;
    SET @i = @i + 1;
END WHILE;

-- 班级5
SET @class_size = 15 + FLOOR(RAND()*11);
SET @i = 1;
WHILE @i <= @class_size DO
    SET @surname = (SELECT surname FROM temp_chinese_names ORDER BY RAND() LIMIT 1);
    SET @gender = IF(RAND() > 0.5, '男', '女');
    SET @name = CONCAT(@surname, IF(@gender = '男', 
        (SELECT male_name FROM temp_chinese_names ORDER BY RAND() LIMIT 1), 
        (SELECT female_name FROM temp_chinese_names ORDER BY RAND() LIMIT 1)));
    SET @age = 20 + FLOOR(RAND()*10);
    SET @advisor_id = 19 + FLOOR(RAND()*5);
    
    INSERT INTO student (stu_id, class_id, name, origin, graduate_school, major, enroll_time, graduate_time, education, advisor_id, age, gender)
    VALUES (@stu_id, 5, @name, '浙江', '浙江大学', '网络工程', '2025-06-29', '2025-09-29', '本科', @advisor_id, @age, @gender);
    
    SET @stu_id = @stu_id + 1;
    SET @i = @i + 1;
END WHILE;

-- 班级6
SET @class_size = 15 + FLOOR(RAND()*11);
SET @i = 1;
WHILE @i <= @class_size DO
    SET @surname = (SELECT surname FROM temp_chinese_names ORDER BY RAND() LIMIT 1);
    SET @gender = IF(RAND() > 0.5, '男', '女');
    SET @name = CONCAT(@surname, IF(@gender = '男', 
        (SELECT male_name FROM temp_chinese_names ORDER BY RAND() LIMIT 1), 
        (SELECT female_name FROM temp_chinese_names ORDER BY RAND() LIMIT 1)));
    SET @age = 20 + FLOOR(RAND()*10);
    SET @advisor_id = 19 + FLOOR(RAND()*5);
    
    INSERT INTO student (stu_id, class_id, name, origin, graduate_school, major, enroll_time, graduate_time, education, advisor_id, age, gender)
    VALUES (@stu_id, 6, @name, '山东', '山东大学', '信息安全', '2025-07-06', '2025-10-06', '本科', @advisor_id, @age, @gender);
    
    SET @stu_id = @stu_id + 1;
    SET @i = @i + 1;
END WHILE;

-- ========================================
-- 2. 修改score表：更新成绩为50-95之间的随机值，确保有不同水平的学生
-- ========================================

-- 清空现有成绩
TRUNCATE TABLE score;

-- 为每个学生生成4次考试成绩
SET @score_id = 1;
SET @stu_id = 1;

WHILE @stu_id <= (SELECT MAX(stu_id) FROM student) DO
    -- 为每个学生设置一个基础水平
    SET @base_level = RAND();
    
    -- 生成4次考试成绩
    SET @exam_order = 1;
    WHILE @exam_order <= 4 DO
        -- 根据基础水平生成成绩
        IF @base_level < 0.2 THEN
            -- 成绩较差，50-65
            SET @score = 50 + FLOOR(RAND()*16);
        ELSEIF @base_level < 0.5 THEN
            -- 成绩中等，65-80
            SET @score = 65 + FLOOR(RAND()*16);
        ELSEIF @base_level < 0.8 THEN
            -- 成绩良好，80-90
            SET @score = 80 + FLOOR(RAND()*11);
        ELSE
            -- 成绩优秀，90-95
            SET @score = 90 + FLOOR(RAND()*6);
        END IF;
        
        INSERT INTO score (id, stu_id, exam_order, score)
        VALUES (@score_id, @stu_id, @exam_order, @score);
        
        SET @score_id = @score_id + 1;
        SET @exam_order = @exam_order + 1;
    END WHILE;
    
    SET @stu_id = @stu_id + 1;
END WHILE;

-- ========================================
-- 3. 修改teacher表：更新姓名为符合现实的中文名字，将助教老师改为咨询顾问
-- ========================================

-- 更新助教老师为咨询顾问
UPDATE teacher SET position = '咨询顾问' WHERE position = '助教老师';

-- 更新老师姓名
UPDATE teacher SET name = '王老师' WHERE teacher_id = 1;
UPDATE teacher SET name = '李老师' WHERE teacher_id = 2;
UPDATE teacher SET name = '张老师' WHERE teacher_id = 3;
UPDATE teacher SET name = '刘老师' WHERE teacher_id = 4;
UPDATE teacher SET name = '陈老师' WHERE teacher_id = 5;
UPDATE teacher SET name = '杨老师' WHERE teacher_id = 6;
UPDATE teacher SET name = '黄老师' WHERE teacher_id = 7;
UPDATE teacher SET name = '赵老师' WHERE teacher_id = 8;
UPDATE teacher SET name = '吴老师' WHERE teacher_id = 9;
UPDATE teacher SET name = '周老师' WHERE teacher_id = 10;
UPDATE teacher SET name = '徐老师' WHERE teacher_id = 11;
UPDATE teacher SET name = '孙老师' WHERE teacher_id = 12;
UPDATE teacher SET name = '马老师' WHERE teacher_id = 13;
UPDATE teacher SET name = '朱老师' WHERE teacher_id = 14;
UPDATE teacher SET name = '胡老师' WHERE teacher_id = 15;
UPDATE teacher SET name = '郭老师' WHERE teacher_id = 16;
UPDATE teacher SET name = '何老师' WHERE teacher_id = 17;
UPDATE teacher SET name = '高老师' WHERE teacher_id = 18;
UPDATE teacher SET name = '林顾问' WHERE teacher_id = 19;
UPDATE teacher SET name = '罗顾问' WHERE teacher_id = 20;
UPDATE teacher SET name = '郑顾问' WHERE teacher_id = 21;
UPDATE teacher SET name = '梁顾问' WHERE teacher_id = 22;
UPDATE teacher SET name = '谢顾问' WHERE teacher_id = 23;

-- ========================================
-- 4. 重新生成employment表数据
-- ========================================

TRUNCATE TABLE employment;

-- 为每个学生生成就业数据
SET @emp_id = 1;
SET @stu_id = 1;

WHILE @stu_id <= (SELECT MAX(stu_id) FROM student) DO
    SET @class_name = (SELECT class_name FROM class_info WHERE class_id = (SELECT class_id FROM student WHERE stu_id = @stu_id));
    SET @employ_open_time = DATE_ADD((SELECT enroll_time FROM student WHERE stu_id = @stu_id), INTERVAL 89 DAY);
    SET @offer_time = DATE_ADD(@employ_open_time, INTERVAL 3 DAY);
    
    -- 随机公司和薪资
    SET @companies = '腾讯科技,阿里集团,百度在线,字节跳动,美团,京东,拼多多,滴滴,携程,网易';
    SET @company_index = FLOOR(RAND()*10) + 1;
    SET @company = SUBSTRING_INDEX(SUBSTRING_INDEX(@companies, ',', @company_index), ',', -1);
    SET @salary = 10000 + FLOOR(RAND()*20000);
    
    INSERT INTO employment (id, stu_id, employ_open_time, offer_time, company, salary)
    VALUES (@emp_id, @stu_id, @employ_open_time, @offer_time, @company, @salary);
    
    SET @emp_id = @emp_id + 1;
    SET @stu_id = @stu_id + 1;
END WHILE;

-- ========================================
-- 5. 创建林黛玉会话相关表
-- ========================================

-- 创建会话表
CREATE TABLE IF NOT EXISTS lin_daiyu_sessions (
    id INT PRIMARY KEY AUTO_INCREMENT,
    session_id VARCHAR(64) UNIQUE NOT NULL COMMENT '会话ID',
    user_id VARCHAR(64) NOT NULL COMMENT '用户账号',
    summary TEXT COMMENT '上下文摘要',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP NOT NULL,
    expires_at DATETIME NOT NULL COMMENT '过期时间',
    INDEX idx_session_id (session_id),
    INDEX idx_user_id (user_id),
    INDEX idx_user_session (user_id, session_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='林黛玉会话表';

-- 创建消息表
CREATE TABLE IF NOT EXISTS lin_daiyu_messages (
    id INT PRIMARY KEY AUTO_INCREMENT,
    session_id VARCHAR(64) NOT NULL COMMENT '会话ID',
    role VARCHAR(20) NOT NULL COMMENT '角色: user/assistant',
    content TEXT NOT NULL COMMENT '消息内容',
    emotion_status VARCHAR(20) DEFAULT '中性' COMMENT '情感状态',
    warning VARCHAR(255) DEFAULT NULL COMMENT '警告信息',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL,
    INDEX idx_session_id (session_id),
    FOREIGN KEY (session_id) REFERENCES lin_daiyu_sessions(session_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='林黛玉消息表';

-- ========================================
-- 修改完成
-- ========================================
SELECT '数据库修改完成' AS message;
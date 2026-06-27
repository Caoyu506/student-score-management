-- 1. 删除旧数据库，重新创建（彻底重置表结构）
DROP DATABASE IF EXISTS student_score_management;
CREATE DATABASE student_score_management DEFAULT CHARACTER SET utf8mb4;
USE student_score_management;

-- 2. 重新建表，所有文本字段统一设为VARCHAR(50)
CREATE TABLE IF NOT EXISTS student (
    student_id CHAR(10) NOT NULL COMMENT '学生学号',
    student_name VARCHAR(20) NOT NULL COMMENT '学生姓名',
    gender CHAR(2) NOT NULL COMMENT '学生性别',
    age INT NOT NULL COMMENT '学生年龄',
    college VARCHAR(50) NOT NULL COMMENT '所属学院',
    major VARCHAR(50) NOT NULL COMMENT '所属专业',
    class VARCHAR(50) NOT NULL COMMENT '班级',
    enroll_time DATE NOT NULL COMMENT '入学时间',
    PRIMARY KEY (student_id),
    INDEX idx_student_class (class)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='学生信息表';

CREATE TABLE IF NOT EXISTS teacher (
    teacher_id CHAR(8) NOT NULL COMMENT '教师工号',
    teacher_name VARCHAR(20) NOT NULL COMMENT '教师姓名',
    gender CHAR(2) NOT NULL COMMENT '性别',
    age INT NOT NULL COMMENT '年龄',
    college VARCHAR(50) NOT NULL COMMENT '学院',
    title VARCHAR(20) NOT NULL COMMENT '职称',
    PRIMARY KEY (teacher_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='教师信息表';

CREATE TABLE IF NOT EXISTS course (
    course_id CHAR(8) NOT NULL COMMENT '课程号',
    course_name VARCHAR(50) NOT NULL COMMENT '课程名',
    credit FLOAT NOT NULL COMMENT '学分',
    class_hour INT NOT NULL COMMENT '学时',
    course_type VARCHAR(20) NOT NULL COMMENT '课程类型',
    college VARCHAR(50) NOT NULL COMMENT '开课学院',
    teacher_id CHAR(8) NOT NULL COMMENT '授课教师',
    PRIMARY KEY (course_id),
    FOREIGN KEY (teacher_id) REFERENCES teacher(teacher_id) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='课程表';

CREATE TABLE IF NOT EXISTS score (
    score_id INT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
    student_id CHAR(10) NOT NULL COMMENT '学号',
    course_id CHAR(8) NOT NULL COMMENT '课程号',
    usual_score INT NOT NULL DEFAULT 0 COMMENT '平时成绩',
    final_score INT NOT NULL DEFAULT 0 COMMENT '期末成绩',
    total_score INT NOT NULL DEFAULT 0 COMMENT '总评',
    grade_point FLOAT NOT NULL DEFAULT 0.0 COMMENT '绩点',
    academic_year VARCHAR(9) NOT NULL COMMENT '学年',
    semester INT NOT NULL COMMENT '学期1/2',
    PRIMARY KEY (score_id),
    UNIQUE KEY uk_stu_course_year (student_id,course_id,academic_year,semester),
    FOREIGN KEY (student_id) REFERENCES student(student_id) ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (course_id) REFERENCES course(course_id) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='成绩表';

CREATE TABLE IF NOT EXISTS user (
    user_id CHAR(10) NOT NULL COMMENT '用户id',
    user_name VARCHAR(20) NOT NULL UNIQUE COMMENT '登录账号',
    password VARCHAR(255) NOT NULL COMMENT '加密密码',
    user_role VARCHAR(10) NOT NULL COMMENT '角色学生/教师/管理员',
    related_id CHAR(10) COMMENT '关联学号/工号',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_login_time DATETIME NULL,
    PRIMARY KEY (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='系统用户表';

-- ============================================
-- 触发器：成绩插入时自动计算总评和绩点
-- ============================================
-- 总评 = 平时成绩*30% + 期末成绩*70%
-- 绩点映射：90+→4.0, 85-89→3.7, 80-84→3.0, 75-79→2.7, 70-74→2.0, 65-69→1.7, 60-64→1.0, <60→0
DELIMITER //
CREATE TRIGGER trg_score_calc_insert BEFORE INSERT ON score
FOR EACH ROW
BEGIN
    SET NEW.total_score = ROUND(NEW.usual_score * 0.3 + NEW.final_score * 0.7, 0);
    SET NEW.grade_point =
        CASE
            WHEN NEW.total_score >= 90 THEN 4.0
            WHEN NEW.total_score >= 85 THEN 3.7
            WHEN NEW.total_score >= 80 THEN 3.0
            WHEN NEW.total_score >= 75 THEN 2.7
            WHEN NEW.total_score >= 70 THEN 2.0
            WHEN NEW.total_score >= 65 THEN 1.7
            WHEN NEW.total_score >= 60 THEN 1.0
            ELSE 0.0
        END;
END//

CREATE TRIGGER trg_score_calc_update BEFORE UPDATE ON score
FOR EACH ROW
BEGIN
    SET NEW.total_score = ROUND(NEW.usual_score * 0.3 + NEW.final_score * 0.7, 0);
    SET NEW.grade_point =
        CASE
            WHEN NEW.total_score >= 90 THEN 4.0
            WHEN NEW.total_score >= 85 THEN 3.7
            WHEN NEW.total_score >= 80 THEN 3.0
            WHEN NEW.total_score >= 75 THEN 2.7
            WHEN NEW.total_score >= 70 THEN 2.0
            WHEN NEW.total_score >= 65 THEN 1.7
            WHEN NEW.total_score >= 60 THEN 1.0
            ELSE 0.0
        END;
END//
DELIMITER ;

-- ============================================
-- 视图：学生个人成绩查询
-- ============================================
CREATE VIEW v_student_score AS
SELECT
    sc.score_id,
    sc.student_id,
    s.student_name,
    sc.course_id,
    c.course_name,
    sc.usual_score,
    sc.final_score,
    sc.total_score,
    sc.grade_point,
    sc.academic_year,
    sc.semester
FROM score sc
LEFT JOIN student s ON sc.student_id = s.student_id
LEFT JOIN course c ON sc.course_id = c.course_id;

-- ============================================
-- 视图：成绩统计报表（按课程聚合）
-- ============================================
CREATE VIEW v_score_statistics AS
SELECT
    c.course_id,
    c.course_name,
    ROUND(AVG(sc.total_score), 1) AS avg_score,
    MAX(sc.total_score) AS max_score,
    MIN(sc.total_score) AS min_score,
    SUM(CASE WHEN sc.total_score >= 60 THEN 1 ELSE 0 END) AS pass_count,
    COUNT(*) AS total_count
FROM score sc
LEFT JOIN course c ON sc.course_id = c.course_id
GROUP BY c.course_id, c.course_name;

-- ============================================
-- 插入管理员账号（密码为 123456 的 MD5 值）
-- ============================================
INSERT INTO user(user_id,user_name,password,user_role,related_id)
VALUES ('0000000001','admin','e10adc3949ba59abbe56e057f20f883e','管理员',NULL);

-- ============================================
-- 插入学生用户（用于学生登录查成绩）
-- ============================================
INSERT INTO user(user_id,user_name,password,user_role,related_id) VALUES
('0000000002','001','e10adc3949ba59abbe56e057f20f883e','学生','001'),
('0000000003','002','e10adc3949ba59abbe56e057f20f883e','学生','002'),
('0000000004','003','e10adc3949ba59abbe56e057f20f883e','学生','003');

-- ============================================
-- 插入测试数据
-- ============================================
INSERT INTO teacher(teacher_id,teacher_name,gender,age,college,title)
VALUES
('T1','张老师',   '男',48,'计算机学院','教授'),
('T2','李老师',   '女',32,'计算机学院','讲师');

INSERT INTO student(student_id,student_name,gender,age,college,major,class,enroll_time)
VALUES
('001','张三','男',19,'计算机学院','智能科学与技术','智科2401','2024-09-01'),
('002','李四','女',18,'计算机学院','智能科学与技术','智科2401','2024-09-01'),
('003','王五','男',19,'计算机学院','智能科学与技术','智科2401','2024-09-01');

INSERT INTO course(course_id,course_name,credit,class_hour,course_type,college,teacher_id)
VALUES
('C1','高等数学',  4,64,'专业必修','计算机学院','T1'),
('C2','Python程序设计',3,48,'专业必修','计算机学院','T2');

INSERT INTO score(student_id,course_id,usual_score,final_score,academic_year,semester)
VALUES
('001','C1',85,76,'2025-2026',2),
('001','C2',90,88,'2025-2026',2),
('002','C1',70,65,'2025-2026',2),
('002','C2',82,79,'2025-2026',2),
('003','C1',50,45,'2025-2026',2),
('003','C2',68,62,'2025-2026',2);

-- 手动更新已有数据的 total_score 和 grade_point（因为插入时触发器才会生效，已插入的需要手动更新）
UPDATE score SET
    total_score = ROUND(usual_score * 0.3 + final_score * 0.7, 0),
    grade_point = CASE
        WHEN ROUND(usual_score * 0.3 + final_score * 0.7, 0) >= 90 THEN 4.0
        WHEN ROUND(usual_score * 0.3 + final_score * 0.7, 0) >= 85 THEN 3.7
        WHEN ROUND(usual_score * 0.3 + final_score * 0.7, 0) >= 80 THEN 3.0
        WHEN ROUND(usual_score * 0.3 + final_score * 0.7, 0) >= 75 THEN 2.7
        WHEN ROUND(usual_score * 0.3 + final_score * 0.7, 0) >= 70 THEN 2.0
        WHEN ROUND(usual_score * 0.3 + final_score * 0.7, 0) >= 65 THEN 1.7
        WHEN ROUND(usual_score * 0.3 + final_score * 0.7, 0) >= 60 THEN 1.0
        ELSE 0.0
    END;

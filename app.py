from flask import Flask, request, jsonify, render_template, session
import pymysql
import hashlib
import os
from flask_cors import CORS
from functools import wraps
import re

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "student_score_system_secret_key_2024")
CORS(app, supports_credentials=True)

# 数据库连接配置（密码通过环境变量 DB_PASSWORD 传入，不硬编码）
DB_CONFIG = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "root",
    "password": os.environ.get("DB_PASSWORD", ""),
    "database": "student_score_management",
    "charset": "utf8mb4"
}


def get_db_conn():
    """获取数据库连接和游标"""
    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    return conn, cursor


# ============================================
# 登录状态检查装饰器
# ============================================
def login_required(f):
    """装饰器：检查用户是否已登录"""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user' not in session:
            # 如果是 AJAX API 请求，返回 JSON
            if request.path.startswith('/login') or request.path == '/':
                return f(*args, **kwargs)
            return jsonify({"code": 401, "msg": "请先登录"})
        return f(*args, **kwargs)
    return decorated


# ============================================
# 输入校验工具函数
# ============================================
def validate_student(data):
    """校验学生信息"""
    errors = []
    if not data.get("sid") or len(data["sid"]) > 10:
        errors.append("学号不能为空且不超过10位")
    if not data.get("name") or len(data["name"]) > 20:
        errors.append("姓名不能为空且不超过20位")
    if data.get("gender") not in ("男", "女"):
        errors.append("性别必须为男或女")
    if not data.get("age"):
        errors.append("年龄不能为空")
    else:
        try:
            age = int(data["age"])
            if age < 1 or age > 150:
                errors.append("年龄不合法")
        except (ValueError, TypeError):
            errors.append("年龄必须为数字")
    if not data.get("college"):
        errors.append("学院不能为空")
    if not data.get("major"):
        errors.append("专业不能为空")
    if not data.get("cls"):
        errors.append("班级不能为空")
    if not data.get("time"):
        errors.append("入学时间不能为空")
    return errors


def validate_score(data):
    """校验成绩信息"""
    errors = []
    if not data.get("sid"):
        errors.append("学号不能为空")
    if not data.get("cid"):
        errors.append("课程编号不能为空")
    try:
        usual = int(data.get("usual", -1))
        if usual < 0 or usual > 100:
            errors.append("平时成绩必须在0-100之间")
    except (ValueError, TypeError):
        errors.append("平时成绩必须为数字")
    try:
        final = int(data.get("final", -1))
        if final < 0 or final > 100:
            errors.append("期末成绩必须在0-100之间")
    except (ValueError, TypeError):
        errors.append("期末成绩必须为数字")
    if not data.get("year"):
        errors.append("学年不能为空")
    try:
        sem = int(data.get("sem", 0))
        if sem not in (1, 2):
            errors.append("学期必须为1或2")
    except (ValueError, TypeError):
        errors.append("学期必须为数字")
    return errors


# ============================================
# 登录接口
# ============================================
@app.route("/login", methods=["POST"])
def login():
    data = request.json
    username = data.get("username")
    pwd = data.get("password")
    if not username or not pwd:
        return jsonify({"code": 400, "msg": "账号和密码不能为空"})
    md5_pwd = hashlib.md5(pwd.encode()).hexdigest()
    conn, cur = get_db_conn()
    cur.execute("SELECT * FROM user WHERE user_name=%s AND password=%s", (username, md5_pwd))
    user = cur.fetchone()
    conn.close()
    if user:
        # 将用户信息存入 session
        session['user'] = {
            "user_id": user["user_id"],
            "user_name": user["user_name"],
            "user_role": user["user_role"],
            "related_id": user["related_id"]
        }
        # 更新最后登录时间
        conn2, cur2 = get_db_conn()
        cur2.execute("UPDATE user SET last_login_time=NOW() WHERE user_id=%s", (user["user_id"],))
        conn2.commit()
        conn2.close()
        return jsonify({"code": 200, "msg": "登录成功", "data": user})
    return jsonify({"code": 400, "msg": "账号或密码错误"})


# ============================================
# 退出登录
# ============================================
@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"code": 200, "msg": "已退出登录"})


# ============================================
# 检查登录状态
# ============================================
@app.route("/check_login", methods=["GET"])
def check_login():
    if 'user' in session:
        return jsonify({"code": 200, "data": session['user']})
    return jsonify({"code": 401, "msg": "未登录"})


# ============================================
# 1. 学生信息查询接口
# ============================================
@app.route("/student/list", methods=["GET"])
def get_student():
    conn, cur = get_db_conn()
    cur.execute("SELECT * FROM student")
    res = cur.fetchall()
    conn.close()
    return jsonify({"code": 200, "data": res})


# ============================================
# 新增学生
# ============================================
@app.route("/student/add", methods=["POST"])
def add_student():
    d = request.json
    # 输入校验
    errors = validate_student(d)
    if errors:
        return jsonify({"code": 400, "msg": "；".join(errors)})
    conn, cur = get_db_conn()
    try:
        sql = """INSERT INTO student(student_id,student_name,gender,age,college,major,class,enroll_time)
                 VALUES(%s,%s,%s,%s,%s,%s,%s,%s)"""
        cur.execute(sql, (d["sid"], d["name"], d["gender"], int(d["age"]),
                          d["college"], d["major"], d["cls"], d["time"]))
        conn.commit()
        conn.close()
        return jsonify({"code": 200, "msg": "添加成功"})
    except pymysql.err.IntegrityError as e:
        conn.close()
        if "Duplicate" in str(e):
            return jsonify({"code": 400, "msg": "该学号已存在"})
        return jsonify({"code": 400, "msg": f"数据库错误: {str(e)}"})
    except Exception as e:
        conn.close()
        return jsonify({"code": 400, "msg": f"添加失败: {str(e)}"})


# ============================================
# 编辑学生信息
# ============================================
@app.route("/student/update", methods=["PUT"])
def update_student():
    d = request.json
    sid = d.get("sid")
    if not sid:
        return jsonify({"code": 400, "msg": "学号不能为空"})
    errors = validate_student(d)
    if errors:
        return jsonify({"code": 400, "msg": "；".join(errors)})
    conn, cur = get_db_conn()
    try:
        sql = """UPDATE student SET student_name=%s, gender=%s, age=%s,
                 college=%s, major=%s, class=%s, enroll_time=%s
                 WHERE student_id=%s"""
        cur.execute(sql, (d["name"], d["gender"], int(d["age"]),
                          d["college"], d["major"], d["cls"], d["time"], sid))
        if cur.rowcount == 0:
            conn.close()
            return jsonify({"code": 400, "msg": "未找到该学生"})
        conn.commit()
        conn.close()
        return jsonify({"code": 200, "msg": "修改成功"})
    except Exception as e:
        conn.close()
        return jsonify({"code": 400, "msg": f"修改失败: {str(e)}"})


# ============================================
# 删除学生（会级联删除该学生的成绩记录）
# ============================================
@app.route("/student/delete/<sid>", methods=["DELETE"])
def delete_student(sid):
    conn, cur = get_db_conn()
    try:
        cur.execute("DELETE FROM student WHERE student_id=%s", (sid,))
        if cur.rowcount == 0:
            conn.close()
            return jsonify({"code": 400, "msg": "未找到该学生"})
        conn.commit()
        conn.close()
        return jsonify({"code": 200, "msg": "删除成功（相关成绩已级联删除）"})
    except Exception as e:
        conn.close()
        return jsonify({"code": 400, "msg": f"删除失败: {str(e)}"})


# ============================================
# 2. 课程列表（JOIN teacher 表获取教师姓名）
# ============================================
@app.route("/course/list", methods=["GET"])
def get_course():
    conn, cur = get_db_conn()
    cur.execute("""
        SELECT c.*, t.teacher_name
        FROM course c
        LEFT JOIN teacher t ON c.teacher_id = t.teacher_id
    """)
    res = cur.fetchall()
    conn.close()
    return jsonify({"code": 200, "data": res})


# ============================================
# 3. 成绩录入
# ============================================
@app.route("/score/add", methods=["POST"])
def add_score():
    d = request.json
    # 输入校验
    errors = validate_score(d)
    if errors:
        return jsonify({"code": 400, "msg": "；".join(errors)})

    conn, cur = get_db_conn()
    try:
        sql = """INSERT INTO score(student_id,course_id,usual_score,final_score,academic_year,semester)
                 VALUES(%s,%s,%s,%s,%s,%s)"""
        cur.execute(sql, (d["sid"], d["cid"], int(d["usual"]), int(d["final"]),
                          d["year"], int(d["sem"])))
        conn.commit()
        conn.close()
        return jsonify({"code": 200, "msg": "成绩录入成功，总评和绩点已自动计算"})
    except pymysql.err.IntegrityError as e:
        conn.close()
        err_str = str(e)
        if "foreign key" in err_str.lower() or "a foreign key constraint fails" in err_str.lower():
            return jsonify({"code": 400, "msg": "学号或课程编号不存在，请先添加学生和课程"})
        if "Duplicate" in err_str:
            return jsonify({"code": 400, "msg": "该学生此课程此学年学期的成绩已存在"})
        return jsonify({"code": 400, "msg": f"数据库错误: {err_str}"})
    except Exception as e:
        conn.close()
        return jsonify({"code": 400, "msg": f"录入失败: {str(e)}"})


# ============================================
# 学生个人成绩查询视图
# ============================================
@app.route("/score/my/<sid>", methods=["GET"])
def my_score(sid):
    conn, cur = get_db_conn()
    cur.execute("SELECT * FROM v_student_score WHERE student_id=%s", (sid,))
    res = cur.fetchall()
    conn.close()
    return jsonify({"code": 200, "data": res})


# ============================================
# 统计报表
# ============================================
@app.route("/score/stat", methods=["GET"])
def stat_score():
    conn, cur = get_db_conn()
    cur.execute("SELECT * FROM v_score_statistics")
    res = cur.fetchall()
    conn.close()
    return jsonify({"code": 200, "data": res})


# ============================================
# 页面路由：跳转各个前端页面
# ============================================

@app.route("/")
def index():
    return render_template("login.html")

@app.route("/student")
def student_page():
    return render_template("student.html")

@app.route("/course")
def course_page():
    return render_template("course.html")

@app.route("/score/add/page")
def score_add_page():
    return render_template("score_add.html")

@app.route("/score/my/page")
def my_score_page():
    return render_template("my_score.html")

@app.route("/score/stat/page")
def stat_page():
    return render_template("score_stat.html")


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)

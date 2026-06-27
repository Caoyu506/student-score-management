# 学生成绩管理系统

高校学生成绩管理系统的设计与实现 —— 课程实训项目

## 技术栈

- **后端**: Python Flask
- **数据库**: MySQL
- **前端**: HTML + Bootstrap 5 + 原生 JavaScript

## 功能模块

- 用户登录（管理员 / 学生）
- 学生信息管理（增删改查）
- 课程列表查看
- 成绩录入（自动计算总评和绩点）
- 学生个人成绩查询
- 成绩统计报表（平均分、最高分、最低分、及格率）

## 快速开始

### 1. 环境要求

- Python 3.8+
- MySQL 5.7+

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 初始化数据库

在 MySQL 中执行 `数据库完整初始化.sql` 脚本，会自动建库建表并插入测试数据。

### 4. 配置数据库连接

通过环境变量设置数据库密码（不硬编码在代码中）：

```bash
# Windows (CMD)
set DB_PASSWORD=你的MySQL密码

# Windows (PowerShell)
$env:DB_PASSWORD="你的MySQL密码"

# Linux / macOS
export DB_PASSWORD=你的MySQL密码
```

### 5. 启动项目

```bash
python app.py
```

访问 `http://127.0.0.1:5000`

### 6. 测试账号

| 角色   | 账号  | 密码     |
|--------|-------|----------|
| 管理员 | admin | 123456   |
| 学生   | 001   | 123456   |
| 学生   | 002   | 123456   |
| 学生   | 003   | 123456   |

## 项目结构

```
├── app.py                  # Flask 主程序
├── requirements.txt        # Python 依赖
├── 数据库完整初始化.sql      # 数据库建表脚本 + 测试数据
├── templates/
│   ├── login.html          # 登录页
│   ├── student.html        # 学生管理页
│   ├── course.html         # 课程列表页
│   ├── score_add.html      # 成绩录入页
│   ├── my_score.html       # 个人成绩查询页
│   └── score_stat.html     # 成绩统计报表页
└── README.md
```

## 绩点计算规则

- 总评 = 平时成绩 × 30% + 期末成绩 × 70%
- 绩点映射：90+→4.0, 85-89→3.7, 80-84→3.0, 75-79→2.7, 70-74→2.0, 65-69→1.7, 60-64→1.0, <60→0

## 说明

本项目为数据库课程实训作品，仅供学习参考。

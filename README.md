# 项目说明

## 目录结构
- `frontend`：前端项目，技术栈为 `Vite + Vue3 + Element Plus`
- `backend`：后端项目，技术栈为 `Django + DRF`
- `database`：数据库相关文件目录，包含 `db.sqlite3` 和数据库备份文件

## 启动方式

### 前端启动
```bash
cd frontend
npm install
npm run dev
```

默认地址：`http://localhost:5173`

### 后端启动
```bash
cd backend
pip install -r requirements.txt
python satan_backend/manage.py migrate
python satan_backend/manage.py runserver 0.0.0.0:8000
```

默认地址：`http://localhost:8000`

### 前后端联调
- 前端通过代理访问后端接口
- 常用流程：登录系统 -> 进入采集模块 -> 发起任务 -> 查看结果

## 登录与认证接口
统一响应结构：`{ code, message, data }`

- `GET /api/auth/csrf`：获取或刷新 CSRF Cookie
- `POST /api/auth/register`：用户注册
- `GET /api/auth/verify-email?token=...`：邮箱验证
- `POST /api/auth/login`：用户登录，返回 `token` 与 `refreshToken`
- `GET /api/auth/me`：获取当前用户信息
- `POST /api/auth/refresh`：刷新 JWT
- `POST /api/auth/logout`：退出登录

## 数据库说明

### 默认数据库
- 默认使用 `MySQL`
- 默认库名：`satan_db`
- 配置文件：项目根目录 `.env`
- 示例配置：`.env.example`

### MySQL 配置项
- `DB_ENGINE=mysql`
- `DB_NAME=satan_db`
- `DB_USER=root`
- `DB_PASSWORD=你的密码`
- `DB_HOST=127.0.0.1`
- `DB_PORT=3306`

### SQLite 回退
如果没有配置 MySQL，可将 `.env` 中的 `DB_ENGINE` 改为 `sqlite`。  
SQLite 文件位置：

```text
database/db.sqlite3
```

### 数据库备份
- MySQL 导出备份文件：`database/satan_db.sql`
- SQLite 数据库文件：`database/db.sqlite3`

## 主要功能模块
- 用户认证与权限控制
- 目标信息收集
- NSLookup 查询
- Whois 查询
- 子域名枚举
- 主机发现
- 端口扫描
- 技术栈识别
- WAF 识别
- CMS 识别
- 目录扫描
- 漏洞扫描
- 数据统计与分析

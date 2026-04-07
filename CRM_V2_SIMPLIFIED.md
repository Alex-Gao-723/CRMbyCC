# CRM 管理系统 - 简化版本 (V2)

## 📋 项目简介

这是一个**简化版本**的CRM（客户关系管理）系统，相比原版本进行了大幅精简：
- 简化的功能设计
- 现代化的UI/UX（使用Bootstrap 5）
- 更轻量的代码结构
- 易于理解和维护

## ✨ 主要特性

### 功能简化
- **移除复杂评审流程** - 商机直接上线，无需多级审批
- **简化角色系统** - 仅保留 admin（管理员）和 user（普通用户）两个角色
- **精简数据模型** - 核心表只有3个：users、opportunities、projects
- **减少API端点** - 仅保留必要的接口

### UI优化
- **现代化设计** - 使用Bootstrap 5框架
- **响应式布局** - 完美支持桌面和移动设备
- **卡片式设计** - 清晰的数据展示
- **直观的交互** - 模态框表单、快速操作按钮
- **渐变配色** - 紫色系配色方案，视觉舒适

## 🚀 快速开始

### 安装依赖
```bash
pip install flask flask-cors
```

### 运行应用
```bash
python3 app_v2.py
```

默认监听：`http://127.0.0.1:8723`

### 访问地址
- 登录页面：`http://127.0.0.1:8723/crm/login`
- 仪表盘：`http://127.0.0.1:8723/crm/dashboard`

### 演示账号
| 账号 | 密码 | 角色 |
|------|------|------|
| admin | admin123 | 管理员 |

## 📊 核心功能模块

### 1. 仪表盘 (Dashboard)
- 统计指标展示：总商机数、待处理、已上线、上线金额
- 快速导航到其他模块

### 2. 商机管理 (Opportunities)
- **创建商机** - 快速新建商机记录
- **编辑商机** - 修改商机信息
- **上线商机** - 直接将商机转为项目上线
- **删除商机** - 移除商机记录
- **权限控制** - 普通用户只能操作自己的商机

### 3. 项目管理 (Projects)
- **查看项目** - 展示所有已上线的项目
- **项目详情** - 关联商机、实际金额、上线时间等
- **关闭项目** - 完成项目并归档

### 4. 用户管理 (Users)
- **新增用户** - 创建新的系统用户
- **删除用户** - 移除不需要的用户账号
- **角色分配** - 指定用户为普通用户或管理员

## 🗄️ 数据库结构

### Users 表
```sql
id, username, password_hash, email, role, created_at
```

### Opportunities 表
```sql
id, title, customer_name, amount, description, 
status(new/online/closed), user_id, created_at, updated_at
```

### Projects 表
```sql
id, opportunity_id, project_name, actual_amount, 
launch_date, status(active/closed), notes, created_at
```

## 🎨 UI特点

### 页面布局
- **侧边栏导航** - 固定在左侧，支持响应式折叠
- **顶部工具栏** - 显示页面标题、用户信息和操作按钮
- **内容区域** - 主要展示区域，支持响应式网格

### 颜色方案
- 主色：#667eea 紫色
- 辅助色：#764ba2 深紫
- 成功色：#28a745 绿色
- 危险色：#dc3545 红色
- 警告色：#ffc107 橙色

### 交互设计
- **卡片悬停效果** - 鼠标悬停时升起阴影效果
- **模态框表单** - 无页面跳转的流畅操作
- **状态徽章** - 清晰显示商机和项目状态
- **操作按钮** - 快速的内联操作

## 🔌 API 接口清单

### 认证
- `POST /crm/api/login` - 登录
- `GET /crm/api/me` - 当前用户信息

### 商机 API
- `GET /crm/api/opportunities` - 获取商机列表
- `POST /crm/api/opportunities` - 创建商机
- `PUT /crm/api/opportunities/{id}` - 更新商机
- `DELETE /crm/api/opportunities/{id}` - 删除商机
- `POST /crm/api/opportunities/{id}/launch` - 上线商机

### 项目 API
- `GET /crm/api/projects` - 获取项目列表
- `PUT /crm/api/projects/{id}/close` - 关闭项目

### 统计 API
- `GET /crm/api/dashboard/stats` - 获取仪表盘统计数据

### 用户 API (Admin Only)
- `GET /crm/api/users` - 获取用户列表
- `POST /crm/api/users` - 创建用户
- `DELETE /crm/api/users/{id}` - 删除用户

## 📁 文件结构

```
/app_v2.py                        # Flask 后端应用（简化版）
/templates/
├── login_v2.html                 # 登录页面
├── dashboard_v2.html             # 仪表盘
├── opportunities_v2.html         # 商机管理
├── projects_v2.html              # 项目管理
└── users_v2.html                 # 用户管理
/data_v2.db                       # SQLite 数据库（自动创建）
```

## 🔐 安全特性

- ✅ 密码使用SHA256哈希存储
- ✅ Session会话认证
- ✅ 角色权限控制
- ✅ 参数化SQL查询（防SQL注入）
- ✅ HTML转义（防XSS）

## 🎯 与原版本的差异

| 功能 | 原版本 | 简化版本 |
|------|--------|---------|
| 商机评审流程 | 复杂（3级审核） | 简化（直接上线） |
| 用户角色 | 3个（admin/manager/sales） | 2个（admin/user） |
| 数据库表 | 4个 | 3个 |
| 前端框架 | 原生CSS | Bootstrap 5 |
| UI设计 | 基础 | 现代化 |
| 代码行数 | ~1000 | ~600 |

## 🚀 部署建议

### 单机部署
```bash
python3 app_v2.py &
```

### Nginx配置
```nginx
location /crm/ {
    proxy_pass http://127.0.0.1:8723/;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
}
```

### 生产环境
建议使用：
- Gunicorn / uWSGI 作为WSGI服务器
- Nginx 作为反向代理
- SQLite升级为PostgreSQL
- 添加HTTPS支持

## 📝 特别说明

- 本版本为学习和演示用途设计
- 代码简洁易懂，适合学习Flask Web开发
- 可作为企业CRM系统的原型或二次开发基础
- 欢迎反馈和改进建议

---

**版本**: V2 Simplified  
**创建时间**: 2026年4月  
**维护者**: Claude Code

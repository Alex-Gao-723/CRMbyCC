# 🚀 本地运行指南

## 📋 前置要求

- **Python 3.7+** 已安装
- **Git** 已安装
- **Mac/Linux/Windows** 都支持

---

## 📥 第一步：克隆项目

### 从 GitHub 克隆
```bash
git clone https://github.com/Alex-Gao-723/CRMbyCC.git
cd CRMbyCC

# 切换到开发分支
git checkout claude/review-project-summary-oqmHT
```

---

## 🔧 第二步：安装依赖

### Mac/Linux
```bash
# 使用 pip3
pip3 install flask flask-cors

# 或使用 python3 -m pip
python3 -m pip install flask flask-cors
```

### Windows
```bash
# 使用 pip
pip install flask flask-cors

# 或使用 python -m pip
python -m pip install flask flask-cors
```

---

## ▶️ 第三步：启动应用

### 方式一：直接运行（开发模式）
```bash
python3 app_v2.py
```

您会看到：
```
 * Serving Flask app 'app_v2'
 * Debug mode: off
 * Running on http://127.0.0.1:8723
 * Running on http://localhost:8723
```

### 方式二：后台运行（Mac/Linux）
```bash
nohup python3 app_v2.py > crm.log 2>&1 &
```

### 方式三：使用 Gunicorn（生产环境）
```bash
# 先安装 gunicorn
pip install gunicorn

# 运行应用
gunicorn -w 4 -b 127.0.0.1:8723 app_v2:app
```

---

## 🌐 第四步：访问应用

在浏览器打开：
```
http://localhost:8723/crm/login
```

或者：
```
http://127.0.0.1:8723/crm/login
```

---

## 🔑 登录信息

| 字段 | 值 |
|------|-----|
| 用户名 | `admin` |
| 密码 | `admin123` |

---

## 📊 功能模块

登录后可以访问：

1. **仪表盘** `/crm/dashboard`
   - 查看统计数据
   - 快速导航

2. **商机管理** `/crm/opportunities`
   - 创建新商机
   - 编辑商机信息
   - 上线商机转为项目

3. **项目管理** `/crm/projects`
   - 查看已上线项目
   - 关闭项目

4. **用户管理** `/crm/users` (仅管理员)
   - 创建新用户
   - 删除用户

---

## 🗄️ 数据库

### 数据库位置
```
./data_v2.db
```

### 数据库表
- `users` - 用户信息
- `opportunities` - 商机数据
- `projects` - 项目数据

### 重置数据库
```bash
# 删除数据库文件，重启应用时会自动创建新的
rm data_v2.db
python3 app_v2.py
```

---

## 🛠️ 常见问题

### Q: 端口被占用怎么办？
**A**: 编辑 `app_v2.py` 最后一行，改变端口号
```python
app.run(host='0.0.0.0', port=9000, debug=False)  # 改为9000或其他
```

### Q: 无法导入 flask 模块？
**A**: 确保 flask 已安装
```bash
pip3 install flask flask-cors
python3 -c "import flask; print(flask.__version__)"
```

### Q: 页面加载很慢或无法加载？
**A**: 
1. 检查应用是否真的在运行
2. 检查防火墙是否阻止了端口
3. 尝试使用 127.0.0.1 而不是 localhost

### Q: 如何查看应用日志？
**A**: 
```bash
# 如果使用后台运行
tail -f crm.log

# 或直接运行应用查看输出
python3 app_v2.py
```

### Q: 如何停止应用？
**A**:
```bash
# 前台运行：按 Ctrl+C

# 后台运行：找到进程并杀死
ps aux | grep app_v2.py
kill [进程ID]
```

---

## 📱 本地测试

### 测试 API
```bash
# 测试登录
curl -X POST http://localhost:8723/crm/api/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'

# 测试获取统计
curl http://localhost:8723/crm/api/dashboard/stats
```

### 测试页面加载
```bash
# 获取登录页面
curl http://localhost:8723/crm/login | head -50

# 检查HTTP状态
curl -I http://localhost:8723/crm/login
```

---

## 🔒 生产部署建议

### 1. 使用 Gunicorn + Nginx
```bash
# 安装 gunicorn
pip install gunicorn

# 启动 gunicorn
gunicorn -w 4 -b 127.0.0.1:8723 app_v2:app
```

### 2. 使用 HTTPS
- 配置 SSL 证书
- 使用 Nginx 反向代理

### 3. 优化数据库
- 升级到 PostgreSQL
- 添加数据库索引

### 4. 增强安全性
- 修改默认密码
- 使用环境变量管理敏感信息
- 添加速率限制

---

## 📝 项目结构

```
CRMbyCC/
├── app_v2.py                    # Flask 主应用
├── data_v2.db                   # SQLite 数据库（自动创建）
├── templates/
│   ├── login_simple.html        # 登录页面
│   ├── dashboard_v2.html        # 仪表盘
│   ├── opportunities_v2.html    # 商机管理
│   ├── projects_v2.html         # 项目管理
│   └── users_v2.html            # 用户管理
├── README_LOCAL_SETUP.md        # 本指南
├── CRM_V2_SIMPLIFIED.md         # 项目文档
├── PUSH_TO_GITHUB.md            # GitHub推送说明
└── .gitignore                   # Git 配置
```

---

## 🎯 快速开始（3步）

```bash
# 1. 克隆项目
git clone https://github.com/Alex-Gao-723/CRMbyCC.git
cd CRMbyCC
git checkout claude/review-project-summary-oqmHT

# 2. 安装依赖
pip3 install flask flask-cors

# 3. 启动应用
python3 app_v2.py

# 然后打开浏览器访问：
# http://localhost:8723/crm/login
# 账号: admin / 密码: admin123
```

---

## 💡 开发建议

### 调试模式
编辑 `app_v2.py` 最后一行：
```python
app.run(host='0.0.0.0', port=8723, debug=True)  # 改为 True
```

### 添加日志
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### 修改配置
所有配置在 `app_v2.py` 顶部：
```python
URL_PREFIX = '/crm'              # URL前缀
DB_PATH = './data_v2.db'         # 数据库路径
```

---

## 📞 需要帮助？

1. 查看 `CRM_V2_SIMPLIFIED.md` 了解系统设计
2. 查看 `app_v2.py` 理解代码实现
3. 查看 `templates/` 了解前端页面

---

**祝您使用愉快！** ✨

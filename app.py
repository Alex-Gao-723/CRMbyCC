import sqlite3
import hashlib
import secrets
from functools import wraps
from flask import Flask, request, jsonify, render_template_string, session, redirect, url_for
from flask_cors import CORS
import os

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)
CORS(app)

# 应用前缀
URL_PREFIX = '/crm'

DB_PATH = '/www/crm-system/data.db'

def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        email TEXT,
        role TEXT DEFAULT 'sales',
        status INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS opportunities (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        customer_name TEXT NOT NULL,
        customer_contact TEXT,
        description TEXT,
        expected_amount REAL DEFAULT 0,
        expected_close_date DATE,
        sales_id INTEGER NOT NULL,
        status TEXT DEFAULT 'new',
        priority TEXT DEFAULT 'medium',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (sales_id) REFERENCES users(id)
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS reviews (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        opportunity_id INTEGER NOT NULL,
        reviewer_id INTEGER NOT NULL,
        decision TEXT NOT NULL,
        comment TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS projects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        opportunity_id INTEGER NOT NULL,
        project_name TEXT NOT NULL,
        actual_amount REAL DEFAULT 0,
        launch_date DATE,
        status TEXT DEFAULT 'active',
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    admin_hash = hashlib.sha256('Gy280956117'.encode()).hexdigest()
    c.execute('''INSERT OR IGNORE INTO users (id, username, password_hash, email, role, status) 
                 VALUES (1, 'admin', ?, 'admin@crm.local', 'admin', 1)''', 
              (admin_hash,))
    
    conn.commit()
    conn.close()
    print("数据库初始化完成，默认管理员: admin / Gy280956117")

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(URL_PREFIX + '/login')
        return f(*args, **kwargs)
    return decorated_function

def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                return redirect(URL_PREFIX + '/login')
            if session.get('role') not in roles:
                return jsonify({'success': False, 'message': '权限不足'}), 403
            return f(*args, **kwargs)
        return decorated_function
    return decorator

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(URL_PREFIX + '/dashboard')
    return redirect(URL_PREFIX + '/login')

@app.route('/login')
def login_page():
    return render_template_string(open('/www/crm-system/templates/login.html').read())

@app.route('/dashboard')
@login_required
def dashboard():
    return render_template_string(open('/www/crm-system/templates/dashboard.html').read())

@app.route('/opportunities')
@login_required
def opportunities_page():
    return render_template_string(open('/www/crm-system/templates/opportunities.html').read())

@app.route('/users')
@login_required
@role_required('admin')
def users_page():
    return render_template_string(open('/www/crm-system/templates/users.html').read())

@app.route('/reviews')
@login_required
@role_required('admin', 'manager')
def reviews_page():
    return render_template_string(open('/www/crm-system/templates/reviews.html').read())

@app.route('/projects')
@login_required
def projects_page():
    return render_template_string(open('/www/crm-system/templates/projects.html').read())

# API 路由（保留完整功能）
@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '')
    email = data.get('email', '').strip()
    
    if not username or not password:
        return jsonify({'success': False, 'message': '用户名和密码不能为空'}), 400
    if len(password) < 6:
        return jsonify({'success': False, 'message': '密码长度至少6位'}), 400
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT id FROM users WHERE username = ?', (username,))
    if c.fetchone():
        conn.close()
        return jsonify({'success': False, 'message': '用户名已存在'}), 400
    
    password_hash = hash_password(password)
    c.execute('INSERT INTO users (username, password_hash, email, role, status) VALUES (?, ?, ?, ?, ?)',
              (username, password_hash, email, 'sales', 0))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'message': '注册成功，请等待管理员审核'})

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '')
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT id, username, password_hash, role, status FROM users WHERE username = ?', (username,))
    user = c.fetchone()
    conn.close()
    
    if not user:
        return jsonify({'success': False, 'message': '用户名或密码错误'}), 401
    if user[4] == 0:
        return jsonify({'success': False, 'message': '账号正在审核中'}), 403
    if user[4] == 2:
        return jsonify({'success': False, 'message': '账号已被禁用'}), 403
    
    password_hash = hash_password(password)
    if password_hash != user[2]:
        return jsonify({'success': False, 'message': '用户名或密码错误'}), 401
    
    session['user_id'] = user[0]
    session['username'] = user[1]
    session['role'] = user[3]
    
    return jsonify({
        'success': True, 
        'message': '登录成功',
        'user': {'id': user[0], 'username': user[1], 'role': user[3]}
    })

@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'success': True, 'message': '已登出'})

@app.route('/api/me')
@login_required
def get_current_user():
    return jsonify({
        'id': session['user_id'],
        'username': session['username'],
        'role': session['role']
    })

# 用户管理 API
@app.route('/api/users')
@login_required
@role_required('admin')
def get_users():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT id, username, email, role, status, created_at FROM users ORDER BY id DESC')
    users = c.fetchall()
    conn.close()
    return jsonify([{
        'id': u[0], 'username': u[1], 'email': u[2],
        'role': u[3], 'status': u[4], 'created_at': u[5]
    } for u in users])

@app.route('/api/users/<int:user_id>/role', methods=['PUT'])
@login_required
@role_required('admin')
def update_user_role(user_id):
    data = request.get_json()
    role = data.get('role')
    if role not in ['admin', 'manager', 'sales']:
        return jsonify({'success': False, 'message': '无效的角色'}), 400
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('UPDATE users SET role = ? WHERE id = ?', (role, user_id))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'message': '角色更新成功'})

@app.route('/api/users/<int:user_id>/status', methods=['PUT'])
@login_required
@role_required('admin')
def update_user_status(user_id):
    data = request.get_json()
    status = data.get('status')
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('UPDATE users SET status = ? WHERE id = ?', (status, user_id))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'message': '状态更新成功'})

@app.route('/api/users/<int:user_id>', methods=['DELETE'])
@login_required
@role_required('admin')
def delete_user(user_id):
    if user_id == session['user_id']:
        return jsonify({'success': False, 'message': '不能删除自己'}), 400
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('DELETE FROM users WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'message': '用户已删除'})

# 商机管理 API
@app.route('/api/opportunities')
@login_required
def get_opportunities():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    if session['role'] in ['admin', 'manager']:
        c.execute('''SELECT o.*, u.username as sales_name 
                     FROM opportunities o 
                     JOIN users u ON o.sales_id = u.id 
                     ORDER BY o.updated_at DESC''')
    else:
        c.execute('''SELECT o.*, u.username as sales_name 
                     FROM opportunities o 
                     JOIN users u ON o.sales_id = u.id 
                     WHERE o.sales_id = ? 
                     ORDER BY o.updated_at DESC''', (session['user_id'],))
    ops = c.fetchall()
    conn.close()
    return jsonify([{
        'id': o[0], 'title': o[1], 'customer_name': o[2],
        'customer_contact': o[3], 'description': o[4],
        'expected_amount': o[5], 'expected_close_date': o[6],
        'sales_id': o[7], 'status': o[8], 'priority': o[9],
        'created_at': o[10], 'updated_at': o[11], 'sales_name': o[12]
    } for o in ops])

@app.route('/api/opportunities', methods=['POST'])
@login_required
def create_opportunity():
    data = request.get_json()
    title = data.get('title', '').strip()
    customer_name = data.get('customer_name', '').strip()
    if not title or not customer_name:
        return jsonify({'success': False, 'message': '标题和客户名称不能为空'}), 400
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''INSERT INTO opportunities 
                 (title, customer_name, customer_contact, description, 
                  expected_amount, expected_close_date, sales_id, priority)
                 VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
              (title, customer_name, data.get('customer_contact', ''),
               data.get('description', ''), data.get('expected_amount', 0),
               data.get('expected_close_date'), session['user_id'],
               data.get('priority', 'medium')))
    conn.commit()
    opp_id = c.lastrowid
    conn.close()
    return jsonify({'success': True, 'message': '商机创建成功', 'id': opp_id})

@app.route('/api/opportunities/<int:opp_id>')
@login_required
def get_opportunity(opp_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''SELECT o.*, u.username as sales_name 
                 FROM opportunities o 
                 JOIN users u ON o.sales_id = u.id 
                 WHERE o.id = ?''', (opp_id,))
    o = c.fetchone()
    if not o:
        conn.close()
        return jsonify({'success': False, 'message': '商机不存在'}), 404
    if session['role'] not in ['admin', 'manager'] and o[7] != session['user_id']:
        conn.close()
        return jsonify({'success': False, 'message': '无权查看此商机'}), 403
    c.execute('''SELECT r.*, u.username as reviewer_name 
                 FROM reviews r 
                 JOIN users u ON r.reviewer_id = u.id 
                 WHERE r.opportunity_id = ?''', (opp_id,))
    reviews = c.fetchall()
    conn.close()
    return jsonify({
        'opportunity': {
            'id': o[0], 'title': o[1], 'customer_name': o[2],
            'customer_contact': o[3], 'description': o[4],
            'expected_amount': o[5], 'expected_close_date': o[6],
            'sales_id': o[7], 'status': o[8], 'priority': o[9],
            'created_at': o[10], 'updated_at': o[11], 'sales_name': o[12]
        },
        'reviews': [{
            'id': r[0], 'decision': r[3], 'comment': r[4],
            'created_at': r[5], 'reviewer_name': r[6]
        } for r in reviews]
    })

@app.route('/api/opportunities/<int:opp_id>/status', methods=['PUT'])
@login_required
def update_opportunity_status(opp_id):
    data = request.get_json()
    new_status = data.get('status')
    valid_statuses = ['new', 'reviewing', 'approved', 'rejected', 'online', 'closed']
    if new_status not in valid_statuses:
        return jsonify({'success': False, 'message': '无效的状态'}), 400
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT sales_id, status FROM opportunities WHERE id = ?', (opp_id,))
    result = c.fetchone()
    if not result:
        conn.close()
        return jsonify({'success': False, 'message': '商机不存在'}), 404
    if session['role'] == 'sales' and result[0] != session['user_id']:
        conn.close()
        return jsonify({'success': False, 'message': '无权操作此商机'}), 403
    if new_status in ['approved', 'rejected'] and session['role'] not in ['admin', 'manager']:
        conn.close()
        return jsonify({'success': False, 'message': '只有管理员可以评审'}), 403
    c.execute('UPDATE opportunities SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?',
              (new_status, opp_id))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'message': '状态更新成功'})

@app.route('/api/opportunities/<int:opp_id>', methods=['DELETE'])
@login_required
def delete_opportunity(opp_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT sales_id FROM opportunities WHERE id = ?', (opp_id,))
    result = c.fetchone()
    if not result:
        conn.close()
        return jsonify({'success': False, 'message': '商机不存在'}), 404
    if session['role'] not in ['admin', 'manager'] and result[0] != session['user_id']:
        conn.close()
        return jsonify({'success': False, 'message': '无权删除此商机'}), 403
    c.execute('DELETE FROM opportunities WHERE id = ?', (opp_id,))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'message': '商机已删除'})

# 评审 API
@app.route('/api/opportunities/<int:opp_id>/review', methods=['POST'])
@login_required
@role_required('admin', 'manager')
def review_opportunity(opp_id):
    data = request.get_json()
    decision = data.get('decision')
    comment = data.get('comment', '')
    if decision not in ['approved', 'rejected']:
        return jsonify({'success': False, 'message': '无效的决定'}), 400
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('INSERT INTO reviews (opportunity_id, reviewer_id, decision, comment) VALUES (?, ?, ?, ?)',
              (opp_id, session['user_id'], decision, comment))
    new_status = 'approved' if decision == 'approved' else 'rejected'
    c.execute('UPDATE opportunities SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?',
              (new_status, opp_id))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'message': '评审提交成功'})

@app.route('/api/reviews/pending')
@login_required
@role_required('admin', 'manager')
def get_pending_reviews():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''SELECT o.*, u.username as sales_name 
                 FROM opportunities o 
                 JOIN users u ON o.sales_id = u.id 
                 WHERE o.status = 'reviewing'
                 ORDER BY o.created_at DESC''')
    ops = c.fetchall()
    conn.close()
    return jsonify([{
        'id': o[0], 'title': o[1], 'customer_name': o[2],
        'expected_amount': o[5], 'priority': o[9],
        'created_at': o[10], 'sales_name': o[12]
    } for o in ops])

# 项目 API
@app.route('/api/opportunities/<int:opp_id>/launch', methods=['POST'])
@login_required
@role_required('admin', 'manager')
def launch_project(opp_id):
    data = request.get_json()
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE opportunities SET status = 'online', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
              (opp_id,))
    c.execute('''INSERT INTO projects (opportunity_id, project_name, actual_amount, launch_date, notes)
                 VALUES (?, ?, ?, ?, ?)''',
              (opp_id, data.get('project_name', ''), 
               data.get('actual_amount', 0),
               data.get('launch_date'),
               data.get('notes', '')))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'message': '项目上线成功'})

@app.route('/api/projects')
@login_required
def get_projects():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''SELECT p.*, o.title, o.customer_name, u.username as sales_name
                 FROM projects p
                 JOIN opportunities o ON p.opportunity_id = o.id
                 JOIN users u ON o.sales_id = u.id
                 ORDER BY p.created_at DESC''')
    projects = c.fetchall()
    conn.close()
    return jsonify([{
        'id': p[0], 'opportunity_id': p[1], 'project_name': p[2],
        'actual_amount': p[3], 'launch_date': p[4], 'status': p[5],
        'notes': p[6], 'opportunity_title': p[8],
        'customer_name': p[9], 'sales_name': p[10]
    } for p in projects])

@app.route('/api/projects/<int:project_id>/close', methods=['PUT'])
@login_required
@role_required('admin', 'manager')
def close_project(project_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT opportunity_id FROM projects WHERE id = ?', (project_id,))
    result = c.fetchone()
    if result:
        c.execute("UPDATE projects SET status = 'closed' WHERE id = ?", (project_id,))
        c.execute("UPDATE opportunities SET status = 'closed' WHERE id = ?", (result[0],))
        conn.commit()
    conn.close()
    return jsonify({'success': True, 'message': '项目已关闭'})

# 仪表盘统计
@app.route('/api/dashboard/stats')
@login_required
def get_dashboard_stats():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    if session['role'] in ['admin', 'manager']:
        c.execute('SELECT COUNT(*) FROM opportunities')
    else:
        c.execute('SELECT COUNT(*) FROM opportunities WHERE sales_id = ?', (session['user_id'],))
    total = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM opportunities WHERE status = 'reviewing'")
    pending_review = c.fetchone()[0]
    if session['role'] in ['admin', 'manager']:
        c.execute("SELECT COUNT(*) FROM opportunities WHERE status = 'online'")
    else:
        c.execute("SELECT COUNT(*) FROM opportunities WHERE status = 'online' AND sales_id = ?", 
                  (session['user_id'],))
    online = c.fetchone()[0]
    from datetime import datetime
    current_month = datetime.now().strftime('%Y-%m')
    if session['role'] in ['admin', 'manager']:
        c.execute("SELECT COUNT(*) FROM opportunities WHERE strftime('%Y-%m', created_at) = ?", 
                  (current_month,))
    else:
        c.execute("SELECT COUNT(*) FROM opportunities WHERE strftime('%Y-%m', created_at) = ? AND sales_id = ?", 
                  (current_month, session['user_id']))
    this_month = c.fetchone()[0]
    conn.close()
    return jsonify({
        'total': total,
        'pending_review': pending_review,
        'online': online,
        'this_month': this_month
    })

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=8723, debug=False)

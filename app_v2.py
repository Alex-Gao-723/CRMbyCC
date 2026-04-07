import sqlite3
import hashlib
import secrets
from functools import wraps
from flask import Flask, request, jsonify, render_template, session, redirect, url_for
from flask_cors import CORS
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)

# 配置CORS
CORS(app,
     origins=["http://127.0.0.1:8723", "http://localhost:8723", "http://192.0.2.2:8723"],
     supports_credentials=True,
     allow_headers=["Content-Type", "Accept"],
     methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"])

URL_PREFIX = '/crm'
DB_PATH = './data_v2.db'

# ==================== 数据库初始化 ====================

def init_db():
    os.makedirs(os.path.dirname(DB_PATH) or '.', exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # 用户表
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        email TEXT,
        role TEXT DEFAULT 'user',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    # 商机表
    c.execute('''CREATE TABLE IF NOT EXISTS opportunities (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        customer_name TEXT NOT NULL,
        amount REAL DEFAULT 0,
        description TEXT,
        status TEXT DEFAULT 'new',
        user_id INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    # 项目表
    c.execute('''CREATE TABLE IF NOT EXISTS projects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        opportunity_id INTEGER NOT NULL UNIQUE,
        project_name TEXT NOT NULL,
        actual_amount REAL DEFAULT 0,
        launch_date DATE,
        status TEXT DEFAULT 'active',
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (opportunity_id) REFERENCES opportunities(id)
    )''')

    conn.commit()

    # 插入默认管理员
    try:
        password_hash = hashlib.sha256('admin123'.encode()).hexdigest()
        c.execute('INSERT INTO users (username, password_hash, email, role) VALUES (?, ?, ?, ?)',
                  ('admin', password_hash, 'admin@crm.com', 'admin'))
        conn.commit()
    except sqlite3.IntegrityError:
        pass

    conn.close()

# ==================== 认证装饰器 ====================

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(URL_PREFIX + '/login')
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('role') != 'admin':
            return jsonify({'success': False, 'message': '权限不足'}), 403
        return f(*args, **kwargs)
    return decorated_function

# ==================== 数据库操作 ====================

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# ==================== 页面路由 ====================

@app.route(URL_PREFIX + '/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        # 支持JSON和表单数据
        if request.is_json:
            data = request.get_json()
            username = data.get('username', '')
            password = data.get('password', '')
        else:
            username = request.form.get('username', '')
            password = request.form.get('password', '')

        if not username or not password:
            if request.is_json:
                return jsonify({'success': False, 'message': '用户名和密码不能为空'}), 400
            return redirect(URL_PREFIX + '/login')

        conn = get_db()
        c = conn.cursor()
        password_hash = hashlib.sha256(password.encode()).hexdigest()

        c.execute('SELECT * FROM users WHERE username = ? AND password_hash = ?',
                  (username, password_hash))
        user = c.fetchone()
        conn.close()

        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']

            if request.is_json:
                return jsonify({'success': True, 'redirect': URL_PREFIX + '/dashboard'})
            return redirect(URL_PREFIX + '/dashboard')
        else:
            if request.is_json:
                return jsonify({'success': False, 'message': '用户名或密码错误'}), 401
            return render_template('login_simple.html', url_prefix=URL_PREFIX, error='用户名或密码错误')

    return render_template('login_simple.html', url_prefix=URL_PREFIX, error=None)

@app.route(URL_PREFIX + '/logout')
def logout():
    session.clear()
    return redirect(URL_PREFIX + '/login')

@app.route(URL_PREFIX + '/dashboard')
@login_required
def dashboard():
    return render_template('dashboard_v2.html', url_prefix=URL_PREFIX)

@app.route(URL_PREFIX + '/opportunities')
@login_required
def opportunities():
    return render_template('opportunities_v2.html', url_prefix=URL_PREFIX)

@app.route(URL_PREFIX + '/projects')
@login_required
def projects():
    return render_template('projects_v2.html', url_prefix=URL_PREFIX)

@app.route(URL_PREFIX + '/users')
@login_required
@admin_required
def users():
    return render_template('users_v2.html', url_prefix=URL_PREFIX)

# ==================== API 路由 ====================

@app.route(URL_PREFIX + '/api/login', methods=['POST'])
def api_login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    conn = get_db()
    c = conn.cursor()
    password_hash = hashlib.sha256(password.encode()).hexdigest()

    c.execute('SELECT * FROM users WHERE username = ? AND password_hash = ?',
              (username, password_hash))
    user = c.fetchone()
    conn.close()

    if user:
        session['user_id'] = user['id']
        session['username'] = user['username']
        session['role'] = user['role']
        return jsonify({
            'success': True,
            'user': {
                'id': user['id'],
                'username': user['username'],
                'role': user['role']
            }
        })
    else:
        return jsonify({'success': False, 'message': '用户名或密码错误'}), 401

@app.route(URL_PREFIX + '/api/me')
def api_me():
    if 'user_id' not in session:
        return jsonify({'user': None})
    return jsonify({
        'user': {
            'id': session['user_id'],
            'username': session['username'],
            'role': session['role']
        }
    })

# ==================== 商机 API ====================

@app.route(URL_PREFIX + '/api/opportunities', methods=['GET'])
@login_required
def get_opportunities():
    conn = get_db()
    c = conn.cursor()

    if session['role'] == 'admin':
        c.execute('''SELECT o.*, u.username FROM opportunities o
                     LEFT JOIN users u ON o.user_id = u.id
                     ORDER BY o.created_at DESC''')
    else:
        c.execute('''SELECT o.*, u.username FROM opportunities o
                     LEFT JOIN users u ON o.user_id = u.id
                     WHERE o.user_id = ?
                     ORDER BY o.created_at DESC''', (session['user_id'],))

    opportunities = [dict(row) for row in c.fetchall()]
    conn.close()
    return jsonify(opportunities)

@app.route(URL_PREFIX + '/api/opportunities', methods=['POST'])
@login_required
def create_opportunity():
    data = request.get_json()
    conn = get_db()
    c = conn.cursor()

    c.execute('''INSERT INTO opportunities (title, customer_name, amount, description, user_id)
                 VALUES (?, ?, ?, ?, ?)''',
              (data['title'], data['customer_name'], data.get('amount', 0),
               data.get('description', ''), session['user_id']))

    conn.commit()
    opp_id = c.lastrowid
    conn.close()
    return jsonify({'success': True, 'id': opp_id}), 201

@app.route(URL_PREFIX + '/api/opportunities/<int:id>', methods=['PUT'])
@login_required
def update_opportunity(id):
    data = request.get_json()
    conn = get_db()
    c = conn.cursor()

    # 检查权限
    c.execute('SELECT user_id FROM opportunities WHERE id = ?', (id,))
    opp = c.fetchone()

    if not opp or (opp['user_id'] != session['user_id'] and session['role'] != 'admin'):
        conn.close()
        return jsonify({'success': False, 'message': '权限不足'}), 403

    updates = []
    params = []

    for key in ['title', 'customer_name', 'amount', 'description', 'status']:
        if key in data:
            updates.append(f'{key} = ?')
            params.append(data[key])

    updates.append('updated_at = ?')
    params.append(datetime.now().isoformat())
    params.append(id)

    c.execute(f'UPDATE opportunities SET {", ".join(updates)} WHERE id = ?', params)
    conn.commit()
    conn.close()

    return jsonify({'success': True})

@app.route(URL_PREFIX + '/api/opportunities/<int:id>', methods=['DELETE'])
@login_required
def delete_opportunity(id):
    conn = get_db()
    c = conn.cursor()

    c.execute('SELECT user_id FROM opportunities WHERE id = ?', (id,))
    opp = c.fetchone()

    if not opp or (opp['user_id'] != session['user_id'] and session['role'] != 'admin'):
        conn.close()
        return jsonify({'success': False, 'message': '权限不足'}), 403

    c.execute('DELETE FROM opportunities WHERE id = ?', (id,))
    conn.commit()
    conn.close()

    return jsonify({'success': True})

# ==================== 项目 API ====================

@app.route(URL_PREFIX + '/api/projects', methods=['GET'])
@login_required
def get_projects():
    conn = get_db()
    c = conn.cursor()

    c.execute('''SELECT p.*, o.title, o.customer_name, o.amount FROM projects p
                 JOIN opportunities o ON p.opportunity_id = o.id
                 ORDER BY p.created_at DESC''')

    projects = [dict(row) for row in c.fetchall()]
    conn.close()
    return jsonify(projects)

@app.route(URL_PREFIX + '/api/opportunities/<int:id>/launch', methods=['POST'])
@login_required
def launch_project(id):
    data = request.get_json()
    conn = get_db()
    c = conn.cursor()

    # 检查权限
    c.execute('SELECT user_id FROM opportunities WHERE id = ?', (id,))
    opp = c.fetchone()

    if not opp or (opp['user_id'] != session['user_id'] and session['role'] != 'admin'):
        conn.close()
        return jsonify({'success': False, 'message': '权限不足'}), 403

    try:
        c.execute('''INSERT INTO projects (opportunity_id, project_name, actual_amount, launch_date)
                     VALUES (?, ?, ?, ?)''',
                  (id, data['project_name'], data.get('actual_amount', 0), data.get('launch_date')))

        c.execute('UPDATE opportunities SET status = ? WHERE id = ?', ('online', id))

        conn.commit()
        conn.close()
        return jsonify({'success': True})
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({'success': False, 'message': '项目已存在'}), 400

@app.route(URL_PREFIX + '/api/projects/<int:id>/close', methods=['PUT'])
@login_required
def close_project(id):
    conn = get_db()
    c = conn.cursor()

    c.execute('UPDATE projects SET status = ? WHERE id = ?', ('closed', id))
    c.execute('UPDATE opportunities SET status = ? WHERE id = (SELECT opportunity_id FROM projects WHERE id = ?)',
              ('closed', id))

    conn.commit()
    conn.close()
    return jsonify({'success': True})

# ==================== 统计 API ====================

@app.route(URL_PREFIX + '/api/dashboard/stats')
@login_required
def dashboard_stats():
    conn = get_db()
    c = conn.cursor()

    user_id = session['user_id']
    is_admin = session['role'] == 'admin'

    if is_admin:
        c.execute('SELECT COUNT(*) as total FROM opportunities')
        total = c.fetchone()['total']

        c.execute('SELECT COUNT(*) as pending FROM opportunities WHERE status = ?', ('new',))
        pending = c.fetchone()['pending']

        c.execute('SELECT COUNT(*) as online FROM opportunities WHERE status = ?', ('online',))
        online = c.fetchone()['online']

        c.execute('SELECT SUM(amount) as amount FROM opportunities WHERE status = ?', ('online',))
        amount = c.fetchone()['amount'] or 0
    else:
        c.execute('SELECT COUNT(*) as total FROM opportunities WHERE user_id = ?', (user_id,))
        total = c.fetchone()['total']

        c.execute('SELECT COUNT(*) as pending FROM opportunities WHERE user_id = ? AND status = ?',
                  (user_id, 'new'))
        pending = c.fetchone()['pending']

        c.execute('SELECT COUNT(*) as online FROM opportunities WHERE user_id = ? AND status = ?',
                  (user_id, 'online'))
        online = c.fetchone()['online']

        c.execute('SELECT SUM(amount) as amount FROM opportunities WHERE user_id = ? AND status = ?',
                  (user_id, 'online'))
        amount = c.fetchone()['amount'] or 0

    conn.close()
    return jsonify({
        'total': total,
        'pending': pending,
        'online': online,
        'amount': float(amount)
    })

# ==================== 用户 API ====================

@app.route(URL_PREFIX + '/api/users', methods=['GET'])
@login_required
@admin_required
def get_users():
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT id, username, email, role, created_at FROM users')
    users = [dict(row) for row in c.fetchall()]
    conn.close()
    return jsonify(users)

@app.route(URL_PREFIX + '/api/users', methods=['POST'])
@login_required
@admin_required
def create_user():
    data = request.get_json()
    conn = get_db()
    c = conn.cursor()

    password_hash = hashlib.sha256(data['password'].encode()).hexdigest()

    try:
        c.execute('INSERT INTO users (username, password_hash, email, role) VALUES (?, ?, ?, ?)',
                  (data['username'], password_hash, data.get('email', ''), data.get('role', 'user')))
        conn.commit()
        conn.close()
        return jsonify({'success': True}), 201
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({'success': False, 'message': '用户名已存在'}), 400

@app.route(URL_PREFIX + '/api/users/<int:id>', methods=['DELETE'])
@login_required
@admin_required
def delete_user(id):
    if id == session['user_id']:
        return jsonify({'success': False, 'message': '不能删除自己'}), 400

    conn = get_db()
    c = conn.cursor()
    c.execute('DELETE FROM users WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

# ==================== 启动 ====================

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=8723, debug=False)

import sqlite3
import os
from flask import Flask, render_template, request, redirect, session

app = Flask(__name__)
app.secret_key = 'placeit-secret-key'

def get_db():
    conn = sqlite3.connect('placeit.db')
    return conn

# Create Tables + Sample Companies
def init_db():
    conn = get_db(); c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS students
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, email TEXT UNIQUE, password TEXT, branch TEXT, cgpa REAL)''')
    c.execute('''CREATE TABLE IF NOT EXISTS companies
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, role TEXT, package TEXT, location TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS applications
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT, company TEXT, role TEXT, status TEXT)''')
    # Sample companies - okka sari matrame add avvali
    c.execute("SELECT COUNT(*) FROM companies")
    if c.fetchone()[0] == 0:
        companies = [
            ('TCS', 'Software Engineer', '7 LPA', 'Hyderabad'),
            ('Infosys', 'System Engineer', '6.5 LPA', 'Bangalore'),
            ('Wipro', 'Project Engineer', '6 LPA', 'Chennai'),
            ('Accenture', 'Associate Software Engineer', '7.5 LPA', 'Hyderabad'),
            ('Tech Mahindra', 'Software Developer', '6.2 LPA', 'Pune'),
        ]
        c.executemany("INSERT INTO companies (name, role, package, location) VALUES (?, ?, ?, ?)", companies)
    conn.commit(); conn.close()

init_db()

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']; email = request.form['email']
        password = request.form['password']; branch = request.form['branch']; cgpa = request.form['cgpa']
        conn = get_db(); c = conn.cursor()
        try:
            c.execute("INSERT INTO students (name, email, password, branch, cgpa) VALUES (?, ?, ?, ?, ?)", (name, email, password, branch, cgpa))
            conn.commit()
        except:
            conn.close()
            return "Email already registered! <a href='/login'>Login here</a>"
        conn.close()
        return redirect('/login')
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']; password = request.form['password']
        conn = get_db(); c = conn.cursor()
        c.execute("SELECT * FROM students WHERE email=? AND password=?", (email, password))
        user = c.fetchone(); conn.close()
        if user:
            session['user'] = user[1]; session['email'] = user[2]
            return redirect('/dashboard')
        else:
            return "Invalid Login! <a href='/login'>Try Again</a>"
    return render_template('login.html')

@app.route('/demo-login')
def demo_login():
    conn = get_db(); c = conn.cursor()
    c.execute("SELECT * FROM students WHERE email=?", ('demo@placeit.com',))
    if not c.fetchone():
        c.execute("INSERT INTO students (name, email, password, branch, cgpa) VALUES (?, ?, ?, ?, ?)", ('Demo Student', 'demo@placeit.com', 'demo123', 'CSE', 8.5))
        conn.commit()
    conn.close()
    session['user'] = 'Demo Student'; session['email'] = 'demo@placeit.com'
    return redirect('/dashboard')

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect('/login')
    conn = get_db(); c = conn.cursor()
    c.execute("SELECT * FROM companies")
    companies = c.fetchall()
    c.execute("SELECT company FROM applications WHERE email=?", (session['email'],))
    applied = [row[0] for row in c.fetchall()]
    conn.close()
    return render_template('dashboard.html', user=session['user'], companies=companies, applied=applied)

@app.route('/apply/<int:company_id>')
def apply(company_id):
    if 'user' not in session:
        return redirect('/login')
    conn = get_db(); c = conn.cursor()
    c.execute("SELECT * FROM companies WHERE id=?", (company_id,))
    comp = c.fetchone()
    if comp:
        c.execute("INSERT INTO applications (email, company, role, status) VALUES (?, ?, ?, ?)", (session['email'], comp[1], comp[2], 'Applied'))
        conn.commit()
    conn.close()
    return redirect('/dashboard')

@app.route('/my-applications')
def my_applications():
    if 'user' not in session:
        return redirect('/login')
    conn = get_db(); c = conn.cursor()
    c.execute("SELECT * FROM applications WHERE email=?", (session['email'],))
    apps = c.fetchall(); conn.close()
    return render_template('my_applications.html', apps=apps)

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

# --- ADMIN PANEL ---
@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if request.method == 'POST':
        if request.form['email'] == 'admin@placeit.com' and request.form['password'] == 'admin123':
            session['admin'] = True
            return redirect('/admin/dashboard')
        else:
            return "Wrong Admin Login! Try again - admin@placeit.com / admin123"
    return render_template('admin_login.html')

@app.route('/admin/dashboard')
def admin_dashboard():
    if 'admin' not in session:
        return redirect('/admin')
    conn = get_db(); c = conn.cursor()
    c.execute("SELECT * FROM students"); students = c.fetchall()
    c.execute("SELECT * FROM applications"); applications = c.fetchall()
    c.execute("SELECT * FROM companies"); companies = c.fetchall()
    conn.close()
    return render_template('admin_dashboard.html', students=students, applications=applications, companies=companies, total_students=len(students), total_apps=len(applications))
@app.route('/admin/update-status/<int:application_id>', methods=['POST'])
def update_application_status(application_id):
    if 'admin' not in session:
        return redirect('/admin')

    allowed_statuses = [
        'Applied',
        'Under Review',
        'Shortlisted',
        'Rejected',
        'Selected'
    ]

    new_status = request.form.get('status')

    if new_status not in allowed_statuses:
        return "Invalid application status!", 400

    conn = get_db()
    c = conn.cursor()

    c.execute(
        "UPDATE applications SET status=? WHERE id=?",
        (new_status, application_id)
    )

    conn.commit()
    conn.close()

    return redirect('/admin/dashboard')
@app.route('/admin/logout')
def admin_logout():
    session.pop('admin', None)
    return redirect('/')

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)

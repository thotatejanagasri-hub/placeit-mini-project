from flask import Flask, render_template, request, redirect, session
import sqlite3

app = Flask(__name__)
app.secret_key = "placeit123"

def get_db():
    return sqlite3.connect('placeit.db')

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS students
                 (id INTEGER PRIMARY KEY, name TEXT, email TEXT, password TEXT, branch TEXT, cgpa REAL)''')
    c.execute('''CREATE TABLE IF NOT EXISTS companies
                 (id INTEGER PRIMARY KEY, name TEXT, role TEXT, package TEXT, location TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS applications
                 (id INTEGER PRIMARY KEY, student_email TEXT, company_name TEXT, role TEXT, status TEXT)''')
    # Companies levu ante, sample companies add cheyyi
    c.execute("SELECT COUNT(*) FROM companies")
    if c.fetchone()[0] == 0:
        companies = [
            ('TCS', 'Software Developer', '7 LPA', 'Hyderabad'),
            ('Infosys', 'System Engineer', '6.5 LPA', 'Bangalore'),
            ('Wipro', 'Project Engineer', '5.5 LPA', 'Chennai'),
            ('Accenture', 'Associate Developer', '8 LPA', 'Hyderabad'),
            ('Tech Mahindra', 'Junior Developer', '5 LPA', 'Pune'),
        ]
        c.executemany("INSERT INTO companies (name, role, package, location) VALUES (?, ?, ?, ?)", companies)
    conn.commit()
    conn.close()

init_db()

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        conn = get_db(); c = conn.cursor()
        c.execute("INSERT INTO students (name, email, password, branch, cgpa) VALUES (?, ?, ?, ?, ?)",
                  (request.form['name'], request.form['email'], request.form['password'], request.form['branch'], request.form['cgpa']))
        conn.commit(); conn.close()
        return redirect('/login')
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        conn = get_db(); c = conn.cursor()
        c.execute("SELECT * FROM students WHERE email=? AND password=?", (request.form['email'], request.form['password']))
        user = c.fetchone(); conn.close()
        if user:
            session['user'] = user[1]
            session['email'] = user[2]
            return redirect('/dashboard')
        else:
            return "Wrong Email / Password!"
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect('/login')
    conn = get_db(); c = conn.cursor()
    c.execute("SELECT * FROM companies")
    companies = c.fetchall()
    c.execute("SELECT company_name FROM applications WHERE student_email=?", (session['email'],))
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
    c.execute("SELECT * FROM applications WHERE student_email=? AND company_name=?", (session['email'], comp[1]))
    if not c.fetchone():
        c.execute("INSERT INTO applications (student_email, company_name, role, status) VALUES (?, ?, ?, ?)", (session['email'], comp[1], comp[2], 'Applied'))
        conn.commit()
    conn.close()
    return redirect('/dashboard')

@app.route('/my-applications')
def my_applications():
    if 'user' not in session:
        return redirect('/login')
    conn = get_db(); c = conn.cursor()
    c.execute("SELECT * FROM applications WHERE student_email=?", (session['email'],))
    apps = c.fetchall(); conn.close()
    return render_template('my_applications.html', apps=apps, user=session['user'])

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')
# --- ADMIN PANEL ---
@app.route('/admin', methods=['GET', 'POST'])
def admin():
    # Simple Admin Login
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
    c.execute("SELECT * FROM students")
    students = c.fetchall()
    c.execute("SELECT * FROM applications")
    applications = c.fetchall()
    c.execute("SELECT * FROM companies")
    companies = c.fetchall()
    # Counts
    total_students = len(students)
    total_apps = len(applications)
    conn.close()
    return render_template('admin_dashboard.html', students=students, applications=applications, companies=companies, total_students=total_students, total_apps=total_apps)

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin', None)
    return redirect('/')
if __name__ == '__main__':
    app.run()
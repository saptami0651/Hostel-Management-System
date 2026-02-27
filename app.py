from flask import Flask, render_template, request, redirect, url_for, session, flash
import pandas as pd
from werkzeug.security import generate_password_hash, check_password_hash
from filelock import FileLock
import os

app = Flask(__name__)
app.secret_key = 'super_secret_key'

DATA_FILE = "data.xlsx"
LOCK_FILE = "data.lock"
LOCK_TIMEOUT = 5

# Initialize Excel file if not exists
if not os.path.exists(DATA_FILE):
    with pd.ExcelWriter(DATA_FILE, engine='openpyxl') as writer:
        pd.DataFrame(columns=["user_id", "name", "email", "password_hash", "role", "hostel_id", "created_by"]).to_excel(writer, sheet_name='users', index=False)
        pd.DataFrame(columns=["room_id", "hostel_id", "capacity", "occupant_count", "status"]).to_excel(writer, sheet_name='rooms', index=False)
        pd.DataFrame(columns=["complaint_id", "student_id", "complaint_text", "status", "handled_by"]).to_excel(writer, sheet_name='complaints', index=False)

# Helper to read Excel sheets safely
def read_sheet(sheet):
    with FileLock(LOCK_FILE, timeout=LOCK_TIMEOUT):
        return pd.read_excel(DATA_FILE, sheet_name=sheet)

def write_sheet(sheet, df):
    with FileLock(LOCK_FILE, timeout=LOCK_TIMEOUT):
        with pd.ExcelWriter(DATA_FILE, engine='openpyxl', mode='a', if_sheet_exists='replace') as writer:
            df.to_excel(writer, sheet_name=sheet, index=False)

# Create default admin if not exists
def ensure_admin_exists():
    users = read_sheet('users')
    if not ((users['role'] == 'admin').any()):
        admin_user = {
            "user_id": "admin",
            "name": "System Admin",
            "email": "admin@hostel.com",
            "password_hash": "admin123",
            "role": "admin",
            "hostel_id": '',
            "created_by": "system"
        }
        users = pd.concat([users, pd.DataFrame([admin_user])], ignore_index=True)
        write_sheet('users', users)
        print("✅ Default admin created: admin@hostel.com | Password: admin123")
    
    users = read_sheet('users')
    if not ((users['role'] == 'warden').any()):
        admin_user = {
            "user_id": "warden",
            "name": "warden",
            "email": "warden@hostel.com",
            "password_hash": "warden123",
            "role": "warden",
            "hostel_id": '',
            "created_by": "admin"
        }
        users = pd.concat([users, pd.DataFrame([admin_user])], ignore_index=True)
        write_sheet('users', users)
        print("✅ Default admin created: admin@hostel.com | Password: admin123")

ensure_admin_exists()

# ------------------ ROUTES ------------------

@app.route('/')
def home():
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user_id = request.form['user_id'].strip()
        password = request.form['password'].strip()

        users = read_sheet('users')
        user = users[users['user_id'] == user_id]

        if not user.empty and user.iloc[0]['password_hash']== password:
            session['user_id'] = user.iloc[0]['user_id']
            session['role'] = user.iloc[0]['role']
            session['name'] = user.iloc[0]['name']

            if session['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif session['role'] == 'warden':
                return redirect(url_for('warden_dashboard'))
            elif session['role'] == 'student':
                return redirect(url_for('student_dashboard'))
        else:
            flash('Invalid login credentials', 'danger')

    return render_template('login.html')



@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# ------------------ ADMIN DASHBOARD ------------------

@app.route('/admin_dashboard')
def admin_dashboard():
    if session.get('role') != 'admin':
        return redirect(url_for('login'))

    users = read_sheet('users')
    wardens = users[users['role'] == 'warden']
    complaints = read_sheet('complaints')
    rooms = read_sheet('rooms')
    return render_template(
        'admin_dashboard.html',
        name=session['name'],
        wardens=wardens,
        complaints=complaints,
        rooms=rooms
    )

@app.route('/create_warden', methods=['POST'])
def create_warden():
    if session.get('role') != 'admin':
        return redirect(url_for('login'))

    name = request.form['name']
    email = request.form['email']
    password = request.form['password']

    users = read_sheet('users')
    if (users['email'] == email).any():
        flash("Warden with this email already exists!", "danger")
    else:
        new_id = users['user_id'].max() + 1 if not users.empty else 1
        new_warden = {
            "user_id": new_id,
            "name": name,
            "email": email,
            "password_hash": generate_password_hash(password),
            "role": "warden",
            "hostel_id": None,
            "created_by": session['name']
        }
        users = pd.concat([users, pd.DataFrame([new_warden])], ignore_index=True)
        write_sheet('users', users)
        flash("Warden created successfully!", "success")

    return redirect(url_for('admin_dashboard'))

# ------------------ WARDEN DASHBOARD ------------------

@app.route('/warden_dashboard')
def warden_dashboard():
    if session.get('role') != 'warden':
        return redirect(url_for('login'))

    users = read_sheet('users')
    students = users[users['role'] == 'student']
    complaints = read_sheet('complaints')
    rooms = read_sheet('rooms')
    return render_template('warden_dashboard.html', name=session['name'], students=students,complaints=complaints,rooms=rooms)

@app.route('/create_student', methods=['POST'])
def create_student():
    if session.get('role') != 'warden':
        return redirect(url_for('login'))

    name = request.form['name']
    email = request.form['email']
    password = request.form['password']

    users = read_sheet('users')
    if (users['email'] == email).any():
        flash("Student with this email already exists!", "danger")
    else:
        new_id = users['user_id'].max() + 1 if not users.empty else 1
        new_student = {
            "user_id": new_id,
            "name": name,
            "email": email,
            "password_hash": generate_password_hash(password),
            "role": "student",
            "hostel_id": None,
            "created_by": session['name']
        }
        users = pd.concat([users, pd.DataFrame([new_student])], ignore_index=True)
        write_sheet('users', users)
        flash("Student created successfully!", "success")

    return redirect(url_for('warden_dashboard'))

# ------------------ STUDENT DASHBOARD ------------------

@app.route('/student_dashboard')
def student_dashboard():
    if session.get('role') != 'student':
        return redirect(url_for('login'))
    return render_template('student_dashboard.html', name=session['name'])



# -------------------------------------------------------

if __name__ == '__main__':
    ensure_admin_exists()
    app.run(debug=True)

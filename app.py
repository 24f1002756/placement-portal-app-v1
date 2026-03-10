from flask import Flask, render_template, g, request, redirect, session
import sqlite3
import os
from datetime import datetime, date
from werkzeug.utils import secure_filename

app = Flask(__name__, static_folder='static')
app.secret_key = 'key'
DATABASE = "placement.db"
UPLOAD_FOLDER = "static/resumes"
ALLOWED_EXTENSIONS = {"pdf", "doc", "docx"}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def connect_to_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db

# ── HOME ──────────────────────────────────────────────────────────────────────

@app.route('/')
def home():
    return render_template("home.html")

# ── REGISTER ──────────────────────────────────────────────────────────────────

@app.route('/register/company', methods=["GET", "POST"])
def company_registration():
    error = None
    if request.method == "POST":
        name       = request.form["Name"]
        password   = request.form["password"]
        hr_contact = request.form["HR_Contact"]
        website    = request.form["Website"]

        try:
            db = connect_to_db()
            cur = db.cursor()
            cur.execute(
                "INSERT INTO company (username, password, hr_contact, website, approval_status) VALUES (?,?,?,?,'pending')",
                (name, password, hr_contact, website)
            )
            db.commit()
            return redirect("/login")
        except sqlite3.IntegrityError:
            error = "A company with that name already exists."

    return render_template("register_company.html", error=error)

@app.route('/register/student', methods=["GET", "POST"])
def student_registration():
    error = None
    if request.method == "POST":
        name         = request.form["Name"].strip()
        branch       = request.form["Branch"].strip()
        year         = request.form["Year"].strip()
        student_roll = request.form["Roll_Number"].strip()
        email        = request.form["Email"].strip()
        phone        = request.form["Phone"].strip()
        cgpa         = request.form["CGPA"].strip()
        password     = request.form["password"]
        skills       = request.form["skills"].strip()
        linkedin     = request.form["linkedin"].strip()

        # Validations
        if not phone.isdigit() or len(phone) != 10:
            error = "Phone number must be exactly 10 digits."
        elif not year.isdigit() or int(year) not in range(1, 5):
            error = "Year must be between 1 and 4."
        elif len(password) < 6:
            error = "Password must be at least 6 characters."
        else:
            try:
                cgpa_val = float(cgpa)
                if not (0.0 <= cgpa_val <= 10.0):
                    error = "CGPA must be between 0 and 10."
            except ValueError:
                error = "CGPA must be a number."

        if not error:
            # Handle resume upload
            resume_filename = None
            if 'resume' in request.files:
                file = request.files['resume']
                if file and file.filename and allowed_file(file.filename):
                    resume_filename = secure_filename(f"{student_roll}_{file.filename}")
                    file.save(os.path.join(UPLOAD_FOLDER, resume_filename))

            try:
                db = connect_to_db()
                cur = db.cursor()
                cur.execute(
                    """INSERT INTO student
                       (name, student_roll, phone, password, year, email, branch, cgpa, skills, linkedin, resume)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                    (name, student_roll, phone, password, year, email, branch, cgpa_val, skills, linkedin, resume_filename)
                )
                db.commit()
                return redirect("/login")
            except sqlite3.IntegrityError:
                error = "A student with that roll number, phone, or email already exists."

    return render_template("register_student.html", error=error)

# ── LOGIN / LOGOUT ────────────────────────────────────────────────────────────

@app.route('/login', methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        db  = connect_to_db()
        cur = db.cursor()

        cur.execute("SELECT * FROM admin WHERE username=? AND password=?", (username, password))
        admin = cur.fetchone()
        if admin:
            session["role"]    = "admin"
            session["user_id"] = admin["id"]
            return redirect("/dashboard/admin")

        cur.execute("SELECT * FROM company WHERE username=? AND password=?", (username, password))
        company = cur.fetchone()
        if company:
            if company["blacklisted"] if "blacklisted" in company.keys() else 0:
                return render_template("login.html", error="Your company has been blacklisted. Please contact the admin.")
            session["role"]    = "company"
            session["user_id"] = company["id"]
            session["name"]    = company["username"]
            if company["approval_status"] == "pending":
                return render_template("login.html", error="Your registration is pending admin approval.")
            if company["approval_status"] == "rejected":
                return render_template("login.html", error="Your registration was rejected. Please contact the admin.")
            return redirect("/dashboard/company")

        cur.execute("SELECT * FROM student WHERE student_roll=? AND password=?", (username, password))
        student = cur.fetchone()
        if student:
            if student["blacklisted"] if "blacklisted" in student.keys() else 0:
                return render_template("login.html", error="Your account has been blacklisted. Please contact the admin.")
            session["role"]       = "student"
            session["student_id"] = student["id"]
            session["name"]       = student["name"]
            return redirect("/dashboard/student")

        return render_template("login.html", error="Invalid credentials.")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ── ADMIN ─────────────────────────────────────────────────────────────────────

@app.route("/dashboard/admin")
def dashboard_admin():
    if session.get("role") != "admin":
        return "Unauthorized"
    db  = connect_to_db()
    cur = db.cursor()
    cur.execute('SELECT * FROM company WHERE approval_status="pending"')
    pending = cur.fetchall()
    cur.execute("SELECT * FROM student")
    students = cur.fetchall()
    cur.execute("SELECT * FROM company")
    companies = cur.fetchall()
    cur.execute("""
        SELECT d.*, c.username AS company_name,
               COUNT(a.id) AS application_count
        FROM drive d
        JOIN company c ON d.company_id = c.id
        LEFT JOIN application a ON a.drive_id = d.id
        GROUP BY d.id
    """)
    drives = cur.fetchall()
    cur.execute("""
        SELECT a.*, s.name AS student_name, s.branch, s.cgpa,
               d.job_title, c.username AS company_name
        FROM application a
        JOIN student s ON s.id = a.student_id
        JOIN drive d ON d.id = a.drive_id
        JOIN company c ON c.id = d.company_id
        ORDER BY a.application_date DESC
        LIMIT 20
    """)
    recent_applications = cur.fetchall()
    return render_template("dashboard_admin.html", pending=pending, students=students, companies=companies, drives=drives, recent_applications=recent_applications)

@app.route("/admin/approve/<int:company_id>")
def approve_company(company_id):
    if session.get("role") != "admin": return "Unauthorized"
    db = connect_to_db()
    db.execute('UPDATE company SET approval_status="approved" WHERE id=?', (company_id,))
    db.commit()
    return redirect("/dashboard/admin")

@app.route("/admin/reject/<int:company_id>")
def reject_company(company_id):
    if session.get("role") != "admin": return "Unauthorized"
    db = connect_to_db()
    db.execute('UPDATE company SET approval_status="rejected" WHERE id=?', (company_id,))
    db.commit()
    return redirect("/dashboard/admin")

@app.route("/admin/approve_drive/<int:drive_id>")
def approve_drive(drive_id):
    if session.get("role") != "admin": return "Unauthorized"
    db = connect_to_db()
    db.execute("UPDATE drive SET approval_status='approved' WHERE id=?", (drive_id,))
    db.commit()
    return redirect("/dashboard/admin")

@app.route("/admin/reject_drive/<int:drive_id>")
def reject_drive(drive_id):
    if session.get("role") != "admin": return "Unauthorized"
    db = connect_to_db()
    db.execute("UPDATE drive SET approval_status='rejected' WHERE id=?", (drive_id,))
    db.commit()
    return redirect("/dashboard/admin")

@app.route("/admin/blacklist_student/<int:student_id>")
def blacklist_student(student_id):
    if session.get("role") != "admin": return "Unauthorized"
    db  = connect_to_db()
    cur = db.cursor()
    cur.execute("SELECT blacklisted FROM student WHERE id=?", (student_id,))
    row = cur.fetchone()
    cur.execute("UPDATE student SET blacklisted=? WHERE id=?", (0 if row["blacklisted"] else 1, student_id))
    db.commit()
    return redirect(request.referrer or "/dashboard/admin")

@app.route("/admin/blacklist_company/<int:company_id>")
def blacklist_company(company_id):
    if session.get("role") != "admin": return "Unauthorized"
    db  = connect_to_db()
    cur = db.cursor()
    cur.execute("SELECT blacklisted FROM company WHERE id=?", (company_id,))
    row = cur.fetchone()
    new_val = 0 if row["blacklisted"] else 1
    cur.execute("UPDATE company SET blacklisted=? WHERE id=?", (new_val, company_id))
    cur.execute("UPDATE drive SET blacklisted=? WHERE company_id=?", (new_val, company_id))
    db.commit()
    return redirect(request.referrer or "/dashboard/admin")

@app.route("/admin/blacklist_drive/<int:drive_id>")
def blacklist_drive(drive_id):
    if session.get("role") != "admin": return "Unauthorized"
    db  = connect_to_db()
    cur = db.cursor()
    cur.execute("SELECT blacklisted FROM drive WHERE id=?", (drive_id,))
    row = cur.fetchone()
    cur.execute("UPDATE drive SET blacklisted=? WHERE id=?", (0 if row["blacklisted"] else 1, drive_id))
    db.commit()
    return redirect(request.referrer or "/dashboard/admin")

@app.route("/admin/company/<int:company_id>")
def admin_view_company(company_id):
    if session.get("role") != "admin": return "Unauthorized"
    db  = connect_to_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM company WHERE id=?", (company_id,))
    company = cur.fetchone()
    cur.execute("SELECT * FROM drive WHERE company_id=?", (company_id,))
    drives = cur.fetchall()
    return render_template("admin_company.html", company=company, drives=drives)

@app.route("/admin/drive/<int:drive_id>")
def admin_view_drive(drive_id):
    if session.get("role") != "admin": return "Unauthorized"
    db  = connect_to_db()
    cur = db.cursor()
    cur.execute("""
        SELECT d.*, c.username AS company_name FROM drive d
        JOIN company c ON d.company_id = c.id WHERE d.id=?
    """, (drive_id,))
    drive = cur.fetchone()
    cur.execute("""
        SELECT s.*, a.status, a.id AS application_id FROM application a
        JOIN student s ON a.student_id = s.id WHERE a.drive_id=?
    """, (drive_id,))
    applicants = cur.fetchall()
    return render_template("admin_drive.html", drive=drive, applicants=applicants)

@app.route("/admin/student/<int:student_id>")
def admin_view_student(student_id):
    if session.get("role") != "admin": return "Unauthorized"
    db  = connect_to_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM student WHERE id=?", (student_id,))
    student = cur.fetchone()
    cur.execute("""
        SELECT a.*, d.job_title, c.username AS company_name, d.id AS drive_id
        FROM application a
        JOIN drive d ON d.id = a.drive_id
        JOIN company c ON c.id = d.company_id
        WHERE a.student_id=?
        ORDER BY a.application_date DESC
    """, (student_id,))
    applications = cur.fetchall()
    return render_template("admin_student.html", student=student, applications=applications)

# ── COMPANY ───────────────────────────────────────────────────────────────────

@app.route("/dashboard/company")
def company_dashboard():
    if session.get("role") != "company": return "Unauthorized"
    db  = connect_to_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM drive WHERE company_id=?", (session["user_id"],))
    drives = cur.fetchall()
    return render_template("dashboard_company.html", drives=drives)

@app.route("/company/create_drive", methods=["GET", "POST"])
def create_drive():
    if session.get("role") != "company": return "Unauthorized"
    db  = connect_to_db()
    cur = db.cursor()
    cur.execute("SELECT approval_status, blacklisted FROM company WHERE id=?", (session["user_id"],))
    company = cur.fetchone()
    if company["approval_status"] != "approved":
        return "Your company is not yet approved."
    if company["blacklisted"]:
        return "Your company has been blacklisted and cannot create drives."

    error = None
    if request.method == "POST":
        title    = request.form["job_title"]
        desc     = request.form["job_desc"]
        criteria = request.form["eligibility_criteria"]
        deadline = request.form["deadline"]
        salary   = request.form["salary"]
        location = request.form["location"]
        job_type = request.form["job_type"]
        openings = request.form["openings"]

        if deadline and date.fromisoformat(deadline) < date.today():
            error = "Deadline cannot be in the past."
        else:
            cur.execute(
                """INSERT INTO drive
                   (company_id, job_title, job_desc, eligibility_criteria,
                    deadline, salary, location, job_type, openings, approval_status)
                   VALUES (?,?,?,?,?,?,?,?,?,'pending')""",
                (session["user_id"], title, desc, criteria,deadline, salary, location, job_type, openings)
            )
            db.commit()
            return redirect("/dashboard/company")

    return render_template("create_drive.html", error=error)

@app.route("/company/view_applicants/<int:drive_id>")
def view_applicants(drive_id):
    if session.get("role") != "company": return "Unauthorized"
    db  = connect_to_db()
    cur = db.cursor()
    cur.execute("""
        SELECT s.*, a.status, a.id AS application_id FROM application a
        JOIN student s ON a.student_id = s.id WHERE a.drive_id=?
    """, (drive_id,))
    applicants = cur.fetchall()
    return render_template("view_applicants.html", applicants=applicants, drive_id=drive_id)

@app.route("/company/student/<int:student_id>")
def company_view_student(student_id):
    if session.get("role") != "company": return "Unauthorized"
    db  = connect_to_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM student WHERE id=?", (student_id,))
    student = cur.fetchone()
    
    cur.execute("""
        SELECT a.status, a.id AS application_id, d.job_title, a.drive_id FROM application a
        JOIN drive d ON a.drive_id = d.id
        WHERE a.student_id=? AND d.company_id=?
    """, (student_id, session["user_id"]))
    applications = cur.fetchall()
    return render_template("company_student_profile.html", student=student, applications=applications)

@app.route("/company/update_status/<int:application_id>", methods=["POST"])
def update_status(application_id):
    if session.get("role") != "company": return "Unauthorized"
    new_status = request.form["status"]
    db = connect_to_db()
    db.execute("UPDATE application SET status=? WHERE id=?", (new_status, application_id))
    db.commit()
    return redirect(request.referrer)

# ── STUDENT ───────────────────────────────────────────────────────────────────

@app.route("/dashboard/student")
def student_dashboard():
    if session.get("role") != "student": return "Unauthorized"
    student_id = session["student_id"]
    db  = connect_to_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM student WHERE id=?", (student_id,))
    student = cur.fetchone()
    cur.execute("SELECT * FROM company WHERE approval_status='approved' AND blacklisted=0")
    companies = cur.fetchall()
    cur.execute("SELECT COUNT(*) as total FROM application WHERE student_id=?", (student_id,))
    stats = cur.fetchone()
    return render_template("dashboard_student.html", student=student, companies=companies, stats=stats)

@app.route("/student/company/<int:id>")
def student_company(id):
    if session.get("role") != "student": return "Unauthorized"
    db  = connect_to_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM company WHERE id=?", (id,))
    company = cur.fetchone()
    cur.execute("SELECT * FROM drive WHERE company_id=? AND approval_status='approved' AND blacklisted=0", (id,))
    drives = cur.fetchall()
    cur.execute("SELECT * FROM student WHERE id=?", (session["student_id"],))
    student = cur.fetchone()
    return render_template("student_company.html", student=student, company=company, drives=drives)

@app.route("/student/drive/<int:id>", methods=["GET", "POST"])
def student_drive(id):
    if session.get("role") != "student": return "Unauthorized"
    db  = connect_to_db()
    cur = db.cursor()
    cur.execute("""
        SELECT d.*, c.username AS company_name FROM drive d
        JOIN company c ON d.company_id = c.id WHERE d.id=?
    """, (id,))
    drive = cur.fetchone()
    student_id = session["student_id"]
    cur.execute("SELECT * FROM application WHERE student_id=? AND drive_id=?", (student_id, id))
    applied = cur.fetchone()

    if request.method == "POST" and not applied:
        cur.execute("SELECT blacklisted FROM student WHERE id=?", (student_id,))
        if cur.fetchone()["blacklisted"]:
            return "Your account has been blacklisted."
        if drive["blacklisted"]:
            return "This drive has been frozen."
        cur.execute("SELECT blacklisted FROM company WHERE id=?", (drive["company_id"],))
        if cur.fetchone()["blacklisted"]:
            return "This company has been blacklisted."
        cur.execute(
            "INSERT INTO application (student_id, drive_id, status, application_date) VALUES (?,?,'Applied',?)",
            (student_id, id, datetime.now())
        )
        db.commit()
        return redirect("/student/history")

    cur.execute("SELECT * FROM student WHERE id=?", (student_id,))
    student = cur.fetchone()
    return render_template("student_drive.html", student=student, drive=drive, applied=applied)

@app.route("/student/history")
def student_history():
    if session.get("role") != "student": return "Unauthorized"
    db  = connect_to_db()
    cur = db.cursor()
    student_id = session["student_id"]
    cur.execute("""
        SELECT a.*, d.job_title, c.username AS company_name FROM application a
        JOIN drive d ON d.id = a.drive_id
        JOIN company c ON c.id = d.company_id
        WHERE a.student_id=?
    """, (student_id,))
    apps = cur.fetchall()
    cur.execute("SELECT * FROM student WHERE id=?", (student_id,))
    student = cur.fetchone()
    return render_template("student_history.html", student=student, applications=apps)

@app.route("/student/edit-profile", methods=["GET", "POST"])
def student_edit_profile():
    if session.get("role") != "student": return "Unauthorized"
    db  = connect_to_db()
    cur = db.cursor()
    student_id = session["student_id"]

    if request.method == "POST":
        phone   = request.form["phone"]
        cgpa    = request.form["cgpa"]
        skills  = request.form["skills"]
        linkedin = request.form["linkedin"]

        # Handle resume replacement
        cur.execute("SELECT resume FROM student WHERE id=?", (student_id,))
        existing = cur.fetchone()["resume"]
        resume_filename = existing

        if 'resume' in request.files:
            file = request.files['resume']
            if file and file.filename and allowed_file(file.filename):
                cur.execute("SELECT student_roll FROM student WHERE id=?", (student_id,))
                roll = cur.fetchone()["student_roll"]
                resume_filename = secure_filename(f"{roll}_{file.filename}")
                file.save(os.path.join(UPLOAD_FOLDER, resume_filename))

        cur.execute(
            "UPDATE student SET phone=?, cgpa=?, skills=?, linkedin=?, resume=? WHERE id=?",
            (phone, cgpa, skills, linkedin, resume_filename, student_id)
        )
        db.commit()
        return redirect("/dashboard/student")

    cur.execute("SELECT * FROM student WHERE id=?", (student_id,))
    student = cur.fetchone()
    return render_template("student_edit_profile.html", student=student)

if __name__ == "__main__":
    app.run(debug=True)
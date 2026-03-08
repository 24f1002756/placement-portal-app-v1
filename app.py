from flask import Flask, render_template , g, request, redirect, session
import sqlite3
from datetime import datetime 

app = Flask(__name__)
app.secret_key = 'key'
DATABASE = "placement.db"

def connect_to_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.route('/')
def home():
    return render_template("home.html")

#REGISTER SECTION
@app.route('/register/company', methods =["GET","POST"])
def company_registration():
    if request.method == "POST":
        name = request.form["Name"]
        password = request.form["password"]
        hr_contact = request.form["HR_Contact"]
        website = request.form["Website"]
        
        default_approval = 'pending'

        db = connect_to_db()
        cur = db.cursor()
        cur.execute("INSERT INTO company (username, password,hr_contact,website,approval_status) VALUES(?,?,?,?,?)",(name, password, hr_contact,website, default_approval))
        
        db.commit()
        cur.close()
       
        return 'company registered'
    else:
        return render_template("register_company.html")

@app.route('/register/student', methods=["GET","POST"])
def student_registration():

    if request.method == "POST":

        name = request.form["Name"]
        branch = request.form["Branch"]
        year = request.form["Year"]
        student_roll = request.form["Roll_Number"]
        email = request.form["Email"]
        phone = request.form["Phone"]
        cgpa = request.form["CGPA"]
        password = request.form["password"]

        db = connect_to_db()
        cur = db.cursor()

        cur.execute("INSERT INTO student (name, student_roll, phone, password, year, email, branch, cgpa) VALUES (?, ?, ?, ?, ?, ?, ?, ?) ", (name, student_roll, phone, password, year, email, branch, cgpa)) 
        db.commit()
        cur.close()

        return "Student Registered Successfully"

    else:
        return render_template("register_student.html")

#LOGIN AND LOGOUT
@app.route('/login',methods = ["GET","POST"])
def login():
    if request.method == "POST": 
        username = request.form["username"]
        password = request.form['password']
        
        db = connect_to_db()
        cur = db.cursor()
        cur.execute("SELECT * FROM admin WHERE username =? AND password =?",(username,password))
        admin = cur.fetchone()
        if(admin):
            session["role"] = "admin"
            session["user_id"] = admin["id"]
            return redirect("/dashboard/admin")
        
        cur.execute("SELECT * FROM company WHERE username = ? AND password = ?", (username,password))
        company = cur.fetchone()
        if(company):
            session["role"] = "company"
            session["user_id"] = company["id"]
            session["name"] = company["username"]
            approval_status = company['approval_status']
            if(approval_status!= "approved"):
                return "approval pending"
            else:
                return redirect("/dashboard/company")
        
        cur.execute("""SELECT * FROM student WHERE student_roll = ? AND password = ?""" , (username,password))
        student = cur.fetchone()
        if(student):
            session["role"] = "student"
            session["student_id"] = student["id"]
            session["name"] = student["name"]
            return redirect("/dashboard/student")
        
        return "invalid credentials"
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


#ADMIN SECTION
@app.route("/dashboard/admin")
def dashboard_admin():

    if session.get("role") != "admin":
        return "Unauthorized"

    db = connect_to_db()
    cur = db.cursor()

    cur.execute('SELECT * FROM company WHERE approval_status="pending"')
    pending_companies = cur.fetchall()

    cur.execute("SELECT * FROM student")
    students = cur.fetchall()

    cur.execute("SELECT * FROM company")
    companies = cur.fetchall()

    cur.execute("SELECT d.*, c.username AS company_name FROM drive d JOIN company c ON d.company_id = c.id") 
    drives = cur.fetchall()

    return render_template("dashboard_admin.html",pending=pending_companies, students=students,companies=companies,drives = drives)
    

@app.route("/admin/approve/<int:company_id>")
def approve_company(company_id):
    if session.get("role")!="admin":
        return "unauthorized"
    
    db = connect_to_db()
    cur = db.cursor()

    cur.execute('UPDATE company SET approval_status = "approved" WHERE id=?',(company_id,))
    db.commit()

    return redirect("/dashboard/admin")

@app.route("/admin/reject/<int:company_id>")
def reject_company(company_id):
    if session.get("role")!="admin":
        return "Unauthorized"
    
    db = connect_to_db()
    cur = db.cursor()

    cur.execute('UPDATE company SET approval_status = "rejected" WHERE id =?',(company_id,))
    db.commit()

    return redirect("/dashboard/admin")

@app.route("/admin/approve_drive/<int:drive_id>")
def approve_drive(drive_id):

    if session.get("role") != "admin":
        return "Unauthorized"

    db = connect_to_db()
    cur = db.cursor()

    cur.execute(" UPDATE drive SET approval_status = 'approved' WHERE id = ?", (drive_id,))
    db.commit()

    return redirect("/dashboard/admin")

@app.route("/admin/reject_drive/<int:drive_id>")
def reject_drive(drive_id):

    if session.get("role") != "admin":
        return "Unauthorized"

    db = connect_to_db()
    cur = db.cursor()

    cur.execute(" UPDATE drive SET approval_status = 'rejected' WHERE id = ?", (drive_id,))
    db.commit()

    return redirect("/dashboard/admin")


#COMPANY SECTION
@app.route("/dashboard/company")
def company_dashboard():
    if session.get("role")!='company':
        return 'unauthorized'

    company_id = session.get('user_id')
    db = connect_to_db()
    cur = db.cursor()
    
    cur.execute('SELECT * FROM drive WHERE company_id =?',(company_id,))
    drives = cur.fetchall()

    return render_template('dashboard_company.html',drives=drives)

@app.route("/company/create_drive", methods=["GET","POST"])
def create_drive():
    if session.get("role")!="company":
        return "Unauthorized"
    db = connect_to_db()
    cur = db.cursor()

    # check approval
    cur.execute("SELECT approval_status FROM company WHERE id = ?", (session["user_id"],))
    company = cur.fetchone()

    if company["approval_status"] != "approved":
        return "Company not approved yet"
    
    if request.method == "POST":
        title = request.form ["job_title"]
        desc = request.form["job_desc"]
        criteria = request.form["eligibility_criteria"]
        deadline = request.form["deadline"]

        cur.execute("INSERT INTO drive(company_id,job_title,job_desc,eligibility_criteria,deadline,approval_status) VALUES (?,?,?,?,?,'pending') ", (session["user_id"], title, desc, criteria, deadline))

        db.commit()

        return redirect("/dashboard/company")
    return render_template("create_drive.html")

@app.route("/company/view_applicants/<int:drive_id>")
def view_applicants(drive_id):
    if session.get("role")!="company":
        return "Unauthorized"
    
    db = connect_to_db()
    cur = db.cursor()

    cur.execute("SELECT s.*, a.status, a.id AS application_id FROM application a JOIN student s ON a.student_id = s.id WHERE a.drive_id = ?",(drive_id,))
    applicants = cur.fetchall()

    return render_template("view_applicants.html",applicants = applicants)

@app.route("/company/update_status/<int:application_id>", methods=["POST"])
def update_status(application_id):

    new_status = request.form["status"]

    db = connect_to_db()
    cur = db.cursor()

    cur.execute("""
    UPDATE application
    SET status = ?
    WHERE id = ?
    """, (new_status, application_id))

    db.commit()

    return redirect(request.referrer)


#STUDENT SECTION
@app.route("/dashboard/student")
def student_dashboard():

    student_id = session["student_id"]

    db = connect_to_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM student WHERE id=?",(student_id,))
    student = cur.fetchone()

    cur.execute("SELECT * FROM company WHERE approval_status = 'approved'")
    companies = cur.fetchall()

    cur.execute("SELECT COUNT(*) as total, SUM(status='Shortlisted'), SUM(status='Interview') FROM application WHERE student_id=? ",(student_id,))
    stats = cur.fetchone()

    return render_template("dashboard_student.html",student=student,companies=companies,stats=stats)


@app.route("/student/company/<int:id>")
def student_company(id):

    db = connect_to_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM company WHERE id=?",(id,))
    company = cur.fetchone()

    cur.execute(" SELECT * FROM drives WHERE company_id=? AND approved=1 ", (id,))
    drives = cur.fetchall()

    cur.execute("SELECT * FROM student WHERE id=?",(session["student_id"],))
    student = cur.fetchone()

    return render_template("student_company.html",student=student,company=company,drives=drives)


@app.route("/student/drive/<int:id>", methods=["GET","POST"])
def student_drive(id):

    db = connect_to_db()
    cur = db.cursor()

    cur.execute("SELECT drives.*, company.name FROM drives JOIN company ON drives.company_id=company.id WHERE drives.id=? ", (id,))
    drive = cur.fetchone()

    student_id = session["student_id"]

    cur.execute("SELECT * FROM application WHERE student_id=? AND drive_id=? ",(student_id,id))
    applied = cur.fetchone()

    if request.method == "POST" and not applied:

        cur.execute("INSERT INTO application (student_id,drive_id,status,applied_date) VALUES (?,?,?,?) """,(student_id,id,"Applied",datetime.now()))

        db.commit()

        return redirect("/student/history")

    cur.execute("SELECT * FROM  student WHERE id=?", (student_id,))
    student = cur.fetchone()

    return render_template("student_drive.html",student=student,drive=drive,applied=applied)


@app.route("/student/history")
def student_history():

    db = connect_to_db()
    cur = db.cursor()
    student_id = session["student_id"]
    cur.execute("SELECT application.*, drives.title, company.name FROM application JOIN drives ON drives.id=application.drive_id JOIN company ON company.id=drives.company_id WHERE student_id=? ", (student_id,) )
    apps = cur.fetchall()

    cur.execute("SELECT * FROM student WHERE id=?",(student_id,))
    student = cur.fetchone()

    return render_template("student_history.html",student=student,applications=apps)


@app.route("/student/edit-profile", methods=["GET","POST"])
def student_edit_profile():

    db = connect_to_db()
    cur = db.cursor()
    student_id = session["student_id"]

    if request.method == "POST":

        phone = request.form["phone"]
        cgpa = request.form["cgpa"]
        skills = request.form["skills"]
        linkedin = request.form["linkedin"]

        cur.execute("UPDATE student SET phone=?, cgpa=?, skills=?, linkedin=? WHERE id=? ",(phone,cgpa,skills,linkedin,student_id))
        db.commit()

        return redirect("/student/dashboard")

    cur.execute("SELECT * FROM student WHERE id=?",(student_id,))
    student  = cur.fetchone()

    return render_template("student_edit_profile.html",student=student)

if __name__ == "__main__":
    app.run(debug = True)
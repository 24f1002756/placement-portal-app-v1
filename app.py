from flask import Flask, render_template , g, request, redirect, session
import sqlite3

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
    return 'hello'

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

@app.route('/register/student',methods =["GET","POST"])
def student_registration():
    if request.method == "POST":
        name = request.form["Name"]
        branch = request.form["Branch"]   
        student_roll = request.form["Roll_Number"]
        email = request.form["Email"]
        cgpa = request.form["CGPA"]
        password = request.form['password']

        db = connect_to_db()
        cur = db.cursor()
        cur.execute("INSERT INTO student(name,student_roll,password,email,branch,cgpa) VALUES(?,?,?,?,?,?)",(name,student_roll,password,email,branch,cgpa))
        
        db.commit()
        cur.close()
        
        return 'student registered'
    else:
        return render_template("register_student.html")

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
            approval_status = company['approval_status']
            if(approval_status!= "approved"):
                return "approval pending"
            else:
                return redirect("dashboard/company")
        
        cur.execute("""SELECT * FROM student WHERE student_roll = ? AND password = ?""" , (username,password))
        student = cur.fetchone()
        if(student):
            session["role"] = "student"
            session["user_id"] = student["id"]
            return redirect("/dashboard/stduent")
        
        return "invalid credentials"
    return render_template("login.html")

@app.route("/dashboard/admin")
def dashboard_admin():
    if session.get("role")!="admin":
        return "Unauthorized " + str(session.get("roll"))
    
    db = connect_to_db()
    cur = db.cursor()
    
    cur.execute('SELECT * FROM company WHERE approval_status = "pending"')
    pending = cur.fetchall()

    return render_template("dashboard_admin.html",companies=pending)

@app.route("/admin/approve/<int:company_id>")
def approve_company(company_id):
    if session.get("role")!="admin":
        return "unauthorized"
    
    db = connect_to_db()
    cur = db.cursor()

    cur.execute('UPDATE company SET approval_status = "approved" WHERE id=?',(company_id))
    db.commit()

    return redirect("/dashboard/admin")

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

@app.route("/dashboard/student")
def student_dashboard():
    if session.get("role")!='student':
        return 'unauthorized'
    
    student_id = session.get('user_id')

    db = connect_to_db()
    cur = db.execute()

    cur.execute('SELECT * FROM application WHERE student_id=?',(student_id))
    applications = cur.fetchall()

    return render_template("dashboard_student.html",applications = applications)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

if __name__ == "__main__":
    app.run(debug = True)
from flask import Flask, render_template , g, request, session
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
        cur.execute("""INSERT INTO company (username, password,hr_contact,website,approval_status) VALUES(?,?,?,?,?) """,(name, password, hr_contact,website, default_approval))
        
        db.commit()
        cur.close()
       
        return 'company registered'
    else:
        return 'company registration page'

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
        cur.execute(""" INSERT INTO student(name,student_roll,password,email,branch,cgpa) VALUES(?,?,?,?,?,?) """,(name,student_roll,password,email,branch,cgpa))
        
        db.commit()
        cur.close()
        
        return 'student registered'
    else:
        return "student registration page"

@app.route('/login',methods = ["GET","POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form['password']
        
        db = connect_to_db()
        cur = db.cursor()
        cur.execute("""
                     SELECT * FROM admin WHERE username =? AND password =?""",(username,password))
        admin = cur.fetchone()
        if(admin):
            session["role"] = "admin"
            return 'admin logged in'
        
        cur.execute("""
                    SELECT * FROM company WHERE username = ? AND password = ?""", (username,password))
        company = cur.fetchone()
        if(company):
            session["role"] = "company"
            approval_status = company['approval_status']
            if(approval_status!= "approved"):
                return "approval pending"
            else:
                return 'company logged in'
        
        cur.execute("""SELECT * FROM student WHERE student_roll = ? AND password = ?""" , (username,password))
        student = cur.fetchone()
        if(student):
            session["role"] = "student"
            return 'student logged in'
        
    
    return 'Log in page'

if __name__ == "__main__":
    app.run(debug = True)
import sqlite3

DB_path = "placement.db"

def connect_to_db():
    db = sqlite3.connect(DB_path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON;")
    return db

def create_tables():
    db = connect_to_db()
    cur = db.cursor()

    cur.execute("""CREATE TABLE IF NOT EXISTS admin( 
                id INTEGER PRIMARY KEY UNIQUE,
                username TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL
                );""")   #admin table
    
    cur.execute("""CREATE TABLE IF NOT EXISTS company(
                id INTEGER PRIMARY KEY UNIQUE,
                username TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL UNIQUE,
                hr_contact TEXT,
                website TEXT,
                approval_status TEXT DEFAULT 'waiting for approval'
                );""")  #company table
    
    cur.execute("""CREATE TABLE IF NOT EXISTS student(
                id INTEGER PRIMARY KEY UNIQUE,
                name TEXT NOT NULL,
                student_roll TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL UNIQUE,
                email TEXT UNIQUE,
                branch TEXT,
                cgpa REAL
                );""")  #students table

    cur.execute("""CREATE TABLE IF NOT EXISTS drive(
                id INTEGER PRIMARY KEY UNIQUE,
                company_id INTEGER,
                job_title TEXT NOT NULL, 
                job_desc TEXT,
                eligibity_criteria TEXT NOT NULL,
                deadline DATE,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(company_id) REFERENCES company(id) ON DELETE CASCADE
                );""")  #Placement drive table
    
    cur.execute("""CREATE TABLE IF NOT EXISTS application(
                id INTEGER PRIMARY KEY,
                student_id INTEGER NOT NULL,
                drive_id INTEGER NOT NULL,
                application_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status TEXT DEFAULT 'Applied',
                
                FOREIGN KEY(student_id) REFERENCES student(id) ON DELETE CASCADE,
                FOREIGN KEY(drive_id) REFERENCES drive(id) ON DELETE CASCADE
                );""")  #application table

    cur.execute("""CREATE TABLE IF NOT EXISTS placement(
                id INTEGER PRIMARY KEY,
                application_id INTEGER UNIQUE NOT NULL,
                student_id INTEGER NOT NULL,
                company_id INTEGER NOT NULL,
                drive_id INTEGER NOT NULL,
                placed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                
                FOREIGN KEY(application_id) REFERENCES application(id),
                FOREIGN KEY(student_id) REFERENCES student(id),
                FOREIGN KEY(company_id) REFERENCES company(id),
                FOREIGN KEY(drive_id) REFERENCES drive(id)
                );""")  #placement table
     
    db.commit()

def add_admin_data():

    db = connect_to_db()
    cur = db.cursor()
    username = 'admin'
    password = '1111'
    cur.execute('INSERT INTO admin (username,password) VALUES (?,?)',(username,password))

    db.commit()
 
if __name__ == "__main__":
    create_tables()
    add_admin_data()

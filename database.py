import sqlite3

DB_PATH = "placement.db"

def connect_to_db():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON;")
    return db

def create_tables():
    db = connect_to_db()
    cur = db.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS admin (
            id       INTEGER PRIMARY KEY,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS company (
            id              INTEGER PRIMARY KEY,
            username        TEXT NOT NULL UNIQUE,
            password        TEXT NOT NULL,
            hr_contact      TEXT,
            website         TEXT,
            approval_status TEXT DEFAULT 'pending',
            blacklisted     INTEGER DEFAULT 0
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS student (
            id           INTEGER PRIMARY KEY,
            name         TEXT NOT NULL,
            student_roll TEXT NOT NULL UNIQUE,
            phone        TEXT NOT NULL UNIQUE,
            password     TEXT NOT NULL,
            year         TEXT NOT NULL,
            email        TEXT UNIQUE,
            branch       TEXT,
            cgpa         REAL,
            skills       TEXT,
            linkedin     TEXT,
            resume       TEXT,
            blacklisted  INTEGER DEFAULT 0
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS drive (
            id                   INTEGER PRIMARY KEY,
            company_id           INTEGER,
            job_title            TEXT NOT NULL,
            job_desc             TEXT,
            eligibility_criteria TEXT NOT NULL,
            deadline             DATE,
            salary               TEXT,
            location             TEXT,
            job_type             TEXT,
            openings             INTEGER,
            approval_status      TEXT DEFAULT 'pending',
            blacklisted          INTEGER DEFAULT 0,
            created_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (company_id) REFERENCES company(id) ON DELETE CASCADE
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS application (
            id               INTEGER PRIMARY KEY,
            student_id       INTEGER NOT NULL,
            drive_id         INTEGER NOT NULL,
            application_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status           TEXT DEFAULT 'Applied',
            FOREIGN KEY (student_id) REFERENCES student(id) ON DELETE CASCADE,
            FOREIGN KEY (drive_id)   REFERENCES drive(id)   ON DELETE CASCADE
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS placement (
            id             INTEGER PRIMARY KEY,
            application_id INTEGER UNIQUE NOT NULL,
            student_id     INTEGER NOT NULL,
            company_id     INTEGER NOT NULL,
            drive_id       INTEGER NOT NULL,
            placed_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (application_id) REFERENCES application(id),
            FOREIGN KEY (student_id)     REFERENCES student(id),
            FOREIGN KEY (company_id)     REFERENCES company(id),
            FOREIGN KEY (drive_id)       REFERENCES drive(id)
        )
    """)

    db.commit()
    db.close()
    print("Tables created successfully.")

def add_admin():
    db = connect_to_db()
    cur = db.cursor()
    cur.execute("INSERT OR IGNORE INTO admin (username, password) VALUES (?, ?)", ("admin", "1111"))
    db.commit()
    db.close()
    print("Admin user ready.")

if __name__ == "__main__":
    create_tables()
    add_admin()
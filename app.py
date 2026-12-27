import os
import uuid
import csv
import sqlite3

from flask import Flask, render_template, request, redirect, session, Response
from werkzeug.utils import secure_filename

app = Flask(__name__)

UPLOAD_FOLDER = "static/uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

app.secret_key="student_management_dev_key"

# Protect all pages
@app.before_request
def require_login():

    if request.endpoint in ["login", "static"]:
        return

    if not session.get("logged_in"):
        return redirect("/login")

# Database connection
def get_db_connection():
    conn = sqlite3.connect("students.db")
    conn.row_factory = sqlite3.Row
    return conn

def clear_all_students():
    conn = get_db_connection()

    conn.execute("DELETE FROM students")
    conn.execute(
        "DELETE FROM sqlite_sequence WHERE name='students'"
    )

    conn.commit()
    conn.close()


# Create database table
def create_database():

    conn = sqlite3.connect("students.db")

    conn.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            course TEXT NOT NULL
        )
    """)

    # Check existing columns
    columns = ["phone", "address", "dob","photo"]

    existing_columns = [
        row[1] for row in
        conn.execute("PRAGMA table_info(students)").fetchall()
    ]

    # Add missing columns
    for column in columns:
        if column not in existing_columns:
            conn.execute(
                f"ALTER TABLE students ADD COLUMN {column} TEXT"
            )

    conn.commit()
    conn.close()

# Home page
@app.route("/")
def home():
    conn = get_db_connection()

    students = conn.execute(
        "SELECT * FROM students"
    ).fetchall()

    total_students = conn.execute(
        "SELECT COUNT(*) FROM students"
    ).fetchone()[0]

    total_courses = conn.execute(
        "SELECT COUNT(DISTINCT course) FROM students"
    ).fetchone()[0]

    course_summary = conn.execute("""
    SELECT course, COUNT(*) AS total
    FROM students
    GROUP BY course
    """).fetchall()

    course_labels = [row["course"] for row in course_summary]
    course_values = [row["total"] for row in course_summary]

    conn.close()

    return render_template(
    "index.html",
    students=students,
    total_students=total_students,
    total_courses=total_courses,
    course_summary=course_summary,
    course_labels=course_labels,
    course_values=course_values
)

# Add student
@app.route("/add", methods=["POST"])
def add_student():

    name = request.form["name"]
    email = request.form["email"]
    course = request.form["course"]
    phone = request.form["phone"]
    address = request.form["address"]
    dob = request.form["dob"]

    photo = request.files.get('photo')
    photo_filename = ""

    if photo and photo.filename and allowed_file(photo.filename):

        extension = photo.filename.rsplit(".", 1)[1].lower()
        photo_filename = str(uuid.uuid4()) + "." + extension

        photo.save(
            os.path.join(app.config["UPLOAD_FOLDER"], photo_filename)
        )

    conn = get_db_connection()

    conn.execute("""
        INSERT INTO students
        (name, email, course, phone, address, dob, photo)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (name, email, course, phone, address, dob, photo_filename))

    conn.commit()
    conn.close()

    return redirect("/")

# Search students
@app.route("/search")
def search_student():

    keyword = request.args.get("keyword", "")

    conn = get_db_connection()

    students = conn.execute(
        "SELECT * FROM students WHERE name LIKE ?",
        ('%' + keyword + '%',)
    ).fetchall()

    total_students = conn.execute(
    "SELECT COUNT(*) FROM students").fetchone()[0]

    total_courses = conn.execute(
    "SELECT COUNT(DISTINCT course) FROM students").fetchone()[0]

    course_summary = conn.execute("""
    SELECT course, COUNT(*) AS total
    FROM students
    GROUP BY course
    """).fetchall()

    conn.close()

    return render_template(
    "index.html",
    students=students,
    total_students=total_students,
    total_courses=total_courses,
    course_summary=course_summary
)

# Edit student page
@app.route("/edit/<int:id>")
def edit_student(id):

    conn = get_db_connection()

    student = conn.execute(
        "SELECT * FROM students WHERE id = ?",
        (id,)
    ).fetchone()

    conn.close()

    if student is None:
        return "Student not found", 404

    return render_template(
        "edit.html",
        student=student
    )

# Add a view student route
@app.route("/view/<int:id>")
def view_student(id):

    conn = get_db_connection()

    student = conn.execute(
        "SELECT * FROM students WHERE id=?",
        (id,)
    ).fetchone()

    conn.close()

    if student is None:
        return redirect("/")

    return render_template("view.html", student=student)

# Export route
@app.route("/export")
def export_students():

    conn = get_db_connection()

    students = conn.execute(
        "SELECT * FROM students"
    ).fetchall()

    conn.close()

    output = []

    output.append([
        "ID", "Name", "Email", "Course",
        "Phone", "Address", "Date of Birth"
    ])

    for student in students:
        output.append([
            student["id"],
            student["name"],
            student["email"],
            student["course"],
            student["phone"],
            student["address"],
            student["dob"]
        ])

    def generate_csv():
        import io

        output_file = io.StringIO()
        writer = csv.writer(output_file)

        for row in output:
            writer.writerow(row)

        return output_file.getvalue()

    return Response(
        "\ufeff" + generate_csv(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            "attachment; filename=student_records.csv"
        }
    )

# Update student details
@app.route("/update/<int:id>", methods=["POST"])
def update_student(id):

    name = request.form["name"]
    email = request.form["email"]
    course = request.form["course"]
    phone = request.form["phone"]
    address = request.form["address"]
    dob = request.form["dob"]

    photo = request.files.get("photo")

    conn = get_db_connection()

    # Get existing student photo
    student = conn.execute(
        "SELECT photo FROM students WHERE id=?",
        (id,)
    ).fetchone()

    photo_filename = student["photo"] if student else ""

    # Upload new photo if selected
    if photo and photo.filename and allowed_file(photo.filename):
        extension = photo.filename.rsplit(".", 1)[1].lower()
        photo_filename = str(uuid.uuid4()) + "." + extension

        photo.save(
            os.path.join(app.config["UPLOAD_FOLDER"], photo_filename)
        )

    conn.execute("""
        UPDATE students
        SET name=?, email=?, course=?,
            phone=?, address=?, dob=?, photo=?
        WHERE id=?
    """, (
        name, email, course, phone,
        address, dob, photo_filename, id
    ))

    conn.commit()
    conn.close()

    return redirect("/")

# Delete student
@app.route("/delete/<int:id>", methods=["POST"])
def delete_student(id):

    conn = get_db_connection()

    conn.execute(
        "DELETE FROM students WHERE id = ?",
        (id,)
    )

    conn.commit()
    conn.close()

    return redirect("/")

# Login Page
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        # Demo credentials for local practice
        if username == "admin" and password == "admin123":

            session["logged_in"] = True

            return redirect("/")

        else:
            return render_template(
                "login.html",
                error="Invalid username or password"
            )

    return render_template("login.html")

# Logout
@app.route("/logout")
def logout():

    session.pop("logged_in", None)

    return redirect("/login")

create_database()
if __name__ == "__main__":
    app.run(debug=True)
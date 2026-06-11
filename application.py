from flask import Flask, render_template, request, redirect, send_file
import mysql.connector
import pandas as pd
import os
from reportlab.pdfgen import canvas

application = Flask(__name__)

# Database Connection
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="December@123",
    database="studentdb"
)

cursor = db.cursor()

print("Database Connected Successfully")


# Dashboard
@application.route('/')
def dashboard():

    cursor.execute("SELECT COUNT(*) FROM student_analytics")
    total_students = cursor.fetchone()[0]

    cursor.execute("SELECT AVG(percentage) FROM student_analytics")
    result = cursor.fetchone()[0]

    if result:
        average_percentage = round(result, 2)
    else:
        average_percentage = 0

    cursor.execute("""
        SELECT COUNT(*)
        FROM student_analytics
        WHERE grade='A'
    """)
    top_students = cursor.fetchone()[0]

    # Pass Percentage
    cursor.execute("""
        SELECT COUNT(*)
        FROM student_analytics
        WHERE grade IN ('A','B','C')
    """)
    passed_students = cursor.fetchone()[0]

    if total_students > 0:
        pass_percentage = round(
            (passed_students / total_students) * 100,
            2
        )
    else:
        pass_percentage = 0

    # Top 5 Students
    cursor.execute("""
        SELECT student_name, percentage
        FROM student_analytics
        ORDER BY percentage DESC
        LIMIT 5
    """)
    top5_students = cursor.fetchall()

    # Top Performer
    cursor.execute("""
        SELECT student_name, percentage
        FROM student_analytics
        ORDER BY percentage DESC
        LIMIT 1
    """)
    topper = cursor.fetchone()

    # Lowest Performer
    cursor.execute("""
        SELECT student_name, percentage
        FROM student_analytics
        ORDER BY percentage ASC
        LIMIT 1
    """)
    lowest = cursor.fetchone()

    # Subject Average Marks
    cursor.execute("""
        SELECT
            AVG(maths),
            AVG(science),
            AVG(english),
            AVG(python)
        FROM student_analytics
    """)
    subject_avg = cursor.fetchone()

    # Grade Distribution
    cursor.execute("""
        SELECT grade, COUNT(*)
        FROM student_analytics
        GROUP BY grade
    """)
    grade_data = cursor.fetchall()

    grades = []
    counts = []

    for row in grade_data:
        grades.append(row[0])
        counts.append(row[1])

    return render_template(
        'dashboard.html',
        total_students=total_students,
        average_percentage=average_percentage,
        top_students=top_students,
        pass_percentage=pass_percentage,
        top5_students=top5_students,
        grades=grades,
        counts=counts,
        topper=topper,
        lowest=lowest,
        subject_avg=subject_avg
    )
# Add Student Page
@application.route('/add')
def add_student():
    return render_template('add_student_record.html')


# Save Student
@application.route('/save', methods=['POST'])
def save_student():

    student_id = request.form['student_id']
    student_name = request.form['student_name']

    maths = int(request.form['maths'])
    science = int(request.form['science'])
    english = int(request.form['english'])
    python_marks = int(request.form['python'])

    total = maths + science + english + python_marks

    percentage = round(total / 4, 2)

    if percentage >= 90:
        grade = "A"
    elif percentage >= 75:
        grade = "B"
    elif percentage >= 60:
        grade = "C"
    else:
        grade = "D"

    sql = """
    INSERT INTO student_analytics
    (
        student_id,
        student_name,
        maths,
        science,
        english,
        python,
        total,
        percentage,
        grade
    )
    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """

    values = (
        student_id,
        student_name,
        maths,
        science,
        english,
        python_marks,
        total,
        percentage,
        grade
    )

    cursor.execute(sql, values)
    db.commit()

    return redirect('/students')


# View Students + Search
@application.route('/students')
def view_students():

    search = request.args.get('search')
    grade = request.args.get('grade')

    if search or grade:

        sql = """
        SELECT *
        FROM student_analytics
        WHERE 1=1
        """

        values = []

        if search:

            sql += """
            AND (
                student_name LIKE %s
                OR student_id LIKE %s
            )
            """

            values.extend([
                f"%{search}%",
                f"%{search}%"
            ])

        if grade:

            sql += " AND grade=%s "
            values.append(grade)

        sql += " ORDER BY student_id "

        cursor.execute(sql, tuple(values))

    else:

        cursor.execute("""
            SELECT *
            FROM student_analytics
            ORDER BY student_id
        """)

    students = cursor.fetchall()
    total_records = len(students)


    return render_template(
        'student_records.html',
        students=students,
        total_records=total_records
    )

# Student Report
@application.route('/report/<int:id>')
def student_report(id):

    cursor.execute(
        """
        SELECT *
        FROM student_analytics
        WHERE student_id=%s
        """,
        (id,)
    )

    student = cursor.fetchone()

    percentage = student[7]

    cursor.execute(
        """
        SELECT COUNT(*) + 1
        FROM student_analytics
        WHERE percentage > %s
        """,
        (percentage,)
    )

    rank = cursor.fetchone()[0]

    return render_template(
        'student_report.html',
        student=student,
        rank=rank
    )


# Edit Student
@application.route('/edit/<int:id>')
def edit_student(id):

    cursor.execute(
        "SELECT * FROM student_analytics WHERE student_id=%s",
        (id,)
    )

    student = cursor.fetchone()

    return render_template(
        'edit_student.html',
        student=student
    )


# Update Student
@application.route('/update/<int:id>', methods=['POST'])
def update_student(id):

    student_name = request.form['student_name']

    maths = int(request.form['maths'])
    science = int(request.form['science'])
    english = int(request.form['english'])
    python_marks = int(request.form['python'])

    total = maths + science + english + python_marks

    percentage = round(total / 4, 2)

    if percentage >= 90:
        grade = "A"
    elif percentage >= 75:
        grade = "B"
    elif percentage >= 60:
        grade = "C"
    else:
        grade = "D"

    sql = """
    UPDATE student_analytics
    SET student_name=%s,
        maths=%s,
        science=%s,
        english=%s,
        python=%s,
        total=%s,
        percentage=%s,
        grade=%s
    WHERE student_id=%s
    """

    values = (
        student_name,
        maths,
        science,
        english,
        python_marks,
        total,
        percentage,
        grade,
        id
    )

    cursor.execute(sql, values)
    db.commit()

    return redirect('/students')


# Delete Student
@application.route('/delete/<int:id>')
def delete_student(id):

    cursor.execute(
        "DELETE FROM student_analytics WHERE student_id=%s",
        (id,)
    )

    db.commit()

    return redirect('/students')

# Export Students to Excel
@application.route('/export_excel')
def export_excel():

    cursor.execute("""
        SELECT *
        FROM student_analytics
        ORDER BY student_id
    """)

    students = cursor.fetchall()

    columns = [
        "ID",
        "Name",
        "Maths",
        "Science",
        "English",
        "Python",
        "Total",
        "Percentage",
        "Grade"
    ]

    df = pd.DataFrame(
        students,
        columns=columns
    )

    file_path = os.path.join(
        os.getcwd(),
        "student_report.xlsx"
    )

    df.to_excel(
        file_path,
        index=False,
        engine="openpyxl"
    )

    return send_file(
        file_path,
        as_attachment=True
    )

# Export Students to PDF
@application.route('/export_pdf')
def export_pdf():

    cursor.execute("""
        SELECT *
        FROM student_analytics
        ORDER BY student_id
    """)

    students = cursor.fetchall()

    file_path = os.path.join(
        os.getcwd(),
        "student_report.pdf"
    )

    pdf = canvas.Canvas(file_path)

    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(200, 800, "Student Report")

    y = 760

    pdf.setFont("Helvetica", 10)

    for student in students:

        text = (
            f"ID:{student[0]} | "
            f"Name:{student[1]} | "
            f"Percentage:{student[7]} | "
            f"Grade:{student[8]}"
        )

        pdf.drawString(50, y, text)

        y -= 20

        if y < 50:
            pdf.showPage()
            y = 800

    pdf.save()

    return send_file(
        file_path,
        as_attachment=True
    )

# Individual Student PDF Report
@application.route('/student_pdf/<int:id>')
def student_pdf(id):

    cursor.execute(
        """
        SELECT *
        FROM student_analytics
        WHERE student_id=%s
        """,
        (id,)
    )

    student = cursor.fetchone()

    file_path = os.path.join(
        os.getcwd(),
        f"student_{id}_report.pdf"
    )

    pdf = canvas.Canvas(file_path)

    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(
        180,
        800,
        "Student Progress Report"
    )

    pdf.setFont("Helvetica", 12)

    pdf.drawString(50, 740, f"Student ID : {student[0]}")
    pdf.drawString(50, 710, f"Student Name : {student[1]}")
    pdf.drawString(50, 680, f"Maths : {student[2]}")
    pdf.drawString(50, 650, f"Science : {student[3]}")
    pdf.drawString(50, 620, f"English : {student[4]}")
    pdf.drawString(50, 590, f"Python : {student[5]}")
    pdf.drawString(50, 560, f"Total : {student[6]}")
    pdf.drawString(50, 530, f"Percentage : {student[7]}%")
    pdf.drawString(50, 500, f"Grade : {student[8]}")

    pdf.save()

    return send_file(
        file_path,
        as_attachment=True
    )
if __name__ == '__main__':
    application.run(debug=True)
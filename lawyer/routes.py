from flask import Blueprint, render_template, request, redirect, url_for, flash, session
import pymysql
import os
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from flask import current_app

# Lawyer Blueprint
lawyer_bp = Blueprint(
    "lawyer",
    __name__,
    url_prefix="/lawyer",
    template_folder="templates",
    static_folder="static"
)
UPLOAD_FOLDER = "static/uploads/lawyers"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def get_connection():
    return pymysql.connect(
        host="localhost",
        user="root",
        password="",
        database="court",
        cursorclass=pymysql.cursors.DictCursor  # ✅ Correct way
    )


# ===== SIGNUP =====
@lawyer_bp.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        f_name = request.form['f_name']
        m_name = request.form.get('m_name', '')
        l_name = request.form['l_name']
        email = request.form['email']
        password = generate_password_hash(request.form['password'])
        gender = request.form['gender']
        phone = request.form['phone']
        address = request.form['address']
        city = request.form['city']
        state = request.form['state']
        age = request.form['age']
        specialization = request.form['specialization']
        experience = request.form['experience']
        license_number = request.form['license_number']

        conn = get_db()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO lawyer (
                    f_name, m_name, l_name, email, password, gender, phone, 
                    address, city, state, age, specialization, experience, license_number
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (f_name, m_name, l_name, email, password, gender, phone,
                  address, city, state, age, specialization, experience, license_number))
            conn.commit()
            flash("Signup successful! Please login.", "success")
            return redirect(url_for('lawyer.login'))
        except pymysql.err.IntegrityError:
            flash("Email already exists!", "danger")
        finally:
            cursor.close()
            conn.close()

    return render_template('signup.html')

# ===== LOGIN =====
@lawyer_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password_input = request.form['password']

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM lawyer WHERE email=%s", (email,))
        lawyer = cursor.fetchone()
        cursor.close()
        conn.close()

        if lawyer and check_password_hash(lawyer['password'], password_input):
            session['lawyer_id'] = lawyer['lawyer_id']
            session['lawyer_name'] = lawyer['f_name']
            return redirect(url_for('lawyer.lawyer_dashboard'))
        else:
            flash("Invalid email or password!", "danger")

    return render_template('login.html')
@lawyer_bp.route('/dashboard')
def lawyer_dashboard():
    if "lawyer_id" not in session:
        return redirect(url_for('lawyer.login'))

    lawyer_id = session["lawyer_id"]

    conn = get_connection()
    cursor = conn.cursor()

    try:
        # Fetch lawyer details
        cursor.execute("SELECT * FROM lawyer WHERE lawyer_id = %s", (lawyer_id,))
        lawyer_data = cursor.fetchone()

        # Fetch some example dynamic stats (you can customize these)
        cursor.execute("SELECT COUNT(*) AS case_count FROM cases WHERE lawyer_id = %s", (lawyer_id,))
        case_stats = cursor.fetchone()

        cursor.execute("SELECT COUNT(*) AS upcoming_cases FROM cases WHERE lawyer_id = %s AND status = 'Upcoming'", (lawyer_id,))
        upcoming_cases = cursor.fetchone()

    finally:
        cursor.close()
        conn.close()

    return render_template(
        'lawyer_dashboard.html',
        lawyer=lawyer_data,
        case_count=case_stats["case_count"] if case_stats else 0,
        upcoming_cases=upcoming_cases["upcoming_cases"] if upcoming_cases else 0
    )

# ===== PROFILE =====


@lawyer_bp.route("/profile", methods=["GET", "POST"])
def profile():
    if "lawyer_id" not in session:
        return redirect(url_for("lawyer.login"))

    lawyer_id = session["lawyer_id"]
    conn = get_connection()
    cursor = conn.cursor()

    if request.method == "POST":
        f_name = request.form["f_name"]
        l_name = request.form["l_name"]
        email = request.form["email"]
        phone = request.form["phone"]
        specialization = request.form["specialization"]
        experience = request.form["experience"]

        # Handle profile picture upload
        profile_pic = request.files.get("profile_pic")
        filename = None
        if profile_pic and allowed_file(profile_pic.filename):
            filename = secure_filename(profile_pic.filename)
            save_path = os.path.join(current_app.root_path, UPLOAD_FOLDER, filename)
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            profile_pic.save(save_path)

            # Save filename in DB
            cursor.execute("""
                UPDATE lawyer
                SET f_name=%s, l_name=%s, email=%s, phone=%s, specialization=%s, experience=%s, profile_pic=%s
                WHERE lawyer_id=%s
            """, (f_name, l_name, email, phone, specialization, experience, filename, lawyer_id))
        else:
            cursor.execute("""
                UPDATE lawyer
                SET f_name=%s, l_name=%s, email=%s, phone=%s, specialization=%s, experience=%s
                WHERE lawyer_id=%s
            """, (f_name, l_name, email, phone, specialization, experience, lawyer_id))

        conn.commit()
        flash("Profile updated successfully!", "success")
        return redirect(url_for("lawyer.profile"))

    cursor.execute("SELECT * FROM lawyer WHERE lawyer_id=%s", (lawyer_id,))
    lawyer = cursor.fetchone()
    conn.close()

    return render_template("profile.html", lawyer=lawyer)

# ===== LOGOUT =====
@lawyer_bp.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for('lawyer.login'))

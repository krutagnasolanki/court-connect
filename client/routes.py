from flask import Blueprint, render_template, request, redirect, session, url_for
from werkzeug.utils import secure_filename
import pymysql, os

client_bp = Blueprint(
    "client",
    __name__,
    template_folder="templates",
    static_folder="static",
    url_prefix="/client"
)

UPLOAD_FOLDER = os.path.join(client_bp.static_folder, 'client', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

# DB connection
def get_connection():
    return pymysql.connect(
        host='localhost',
        user='root',
        password='',
        database='court',
        cursorclass=pymysql.cursors.DictCursor
    )

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ------------------ LOGIN ------------------
@client_bp.route('/login', methods=['GET', 'POST'])
def login():
    msg = ""
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        connection = get_connection()
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM client WHERE email=%s AND password=%s", (email, password))
            user = cursor.fetchone()
        connection.close()

        if user:
            session["client_id"] = user["id"]
            return redirect(url_for("client.index"))
        else:
            msg = "Invalid email or password"

    return render_template("client/login.html", msg=msg)

# ------------------ INDEX ------------------
@client_bp.route('/index')
def index():
    if "client_id" not in session:
        return redirect(url_for("client.login"))

    client_id = session["client_id"]
    connection = get_connection()
    with connection.cursor() as cursor:
        cursor.execute("SELECT * FROM client WHERE id=%s", (client_id,))
        client = cursor.fetchone()
    connection.close()

    return render_template("client/index.html", client=client)

# ------------------ SIGNUP ------------------
@client_bp.route('/signup', methods=['GET', 'POST'])
def signup():
    msg = ""
    if request.method == 'POST':
        data = (
            request.form['f_name'], request.form['m_name'], request.form['l_name'],
            request.form['email'], request.form['gender'], request.form['age'],
            request.form['occupation'], request.form['address'], request.form['city'],
            request.form['state'], request.form['phone'], request.form['password']
        )

        connection = get_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO client 
                    (f_name, m_name, l_name, email, gender, age, occupation, address, city, state, phone, password)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, data)
            connection.commit()
        except Exception as e:
            msg = f"Error: {str(e)}"
        finally:
            connection.close()

        if not msg:
            return redirect(url_for('client.login'))

    return render_template('client/signup.html', msg=msg)

# ------------------ CLIENT DASHBOARD ------------------
@client_bp.route('/client_dashboard')
def client_dashboard():
    if "client_id" not in session:
        return redirect(url_for("client.login"))

    client_id = session["client_id"]
    connection = get_connection()
    with connection.cursor() as cursor:
        cursor.execute("SELECT * FROM client WHERE id=%s", (client_id,))
        client = cursor.fetchone()

        cursor.execute("""
            SELECT id, client_id, case_title, status, court_date, description,specialization
            FROM client_case
            WHERE client_id=%s
            ORDER BY id DESC
            LIMIT 5
        """, (client_id,))
        cases = cursor.fetchall()

        cursor.execute("SELECT COUNT(*) AS total_cases FROM client_case WHERE client_id=%s", (client_id,))
        total_cases = cursor.fetchone()['total_cases']

    connection.close()
    return render_template("client/client_dashboard.html", client=client, cases=cases, total_cases=total_cases)

# ------------------ EDIT PROFILE ------------------
@client_bp.route("/edit_profile", methods=["GET", "POST"])
def edit_profile():
    if "client_id" not in session:
        return redirect(url_for("client.login"))

    client_id = session["client_id"]
    connection = get_connection()

    if request.method == "POST":
        data = (
            request.form["f_name"], request.form["m_name"], request.form["l_name"],
            request.form["email"], request.form["age"], request.form["phone"],
            request.form["address"], request.form["occupation"], request.form["city"],
            request.form["state"], client_id
        )
        with connection.cursor() as cursor:
            cursor.execute("""
                UPDATE client 
                SET f_name=%s, m_name=%s, l_name=%s, email=%s, age=%s, phone=%s, 
                    address=%s, occupation=%s, city=%s, state=%s 
                WHERE id=%s
            """, data)
        connection.commit()

    with connection.cursor() as cursor:
        cursor.execute("SELECT * FROM client WHERE id=%s", (client_id,))
        client = cursor.fetchone()

    connection.close()
    return render_template("client/edit_profile.html", client=client)

# ------------------ UPLOAD PROFILE IMAGE ------------------
@client_bp.route('/upload_profile_image', methods=['POST'])
def upload_profile_image():
    if 'profile_image' not in request.files:
        return redirect(url_for('client.edit_profile'))

    file = request.files['profile_image']
    if file.filename == '' or not allowed_file(file.filename):
        return redirect(url_for('client.edit_profile'))

    filename = secure_filename(file.filename)
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    file.save(filepath)

    client_id = session.get("client_id")
    if client_id:
        connection = get_connection()
        with connection.cursor() as cursor:
            cursor.execute("UPDATE client SET image=%s WHERE id=%s", (filename, client_id))
        connection.commit()
        connection.close()

    return redirect(url_for('client.edit_profile'))

# ------------------ ADD CASE ------------------
@client_bp.route('/add_case', methods=['GET', 'POST'])
def add_case():
    if request.method == 'POST':
        client_id = session.get('client_id')
        if not client_id:
            return redirect(url_for('client.login'))

        case_title = request.form['case_title']
        description = request.form['description']
        status = "Pending"
        court_date = None
        progress = "Not Started"
        request_update = ""
        specialization = request.form['specialization']  # Criminal, Civil, etc.
        
        connection = get_connection()
        with connection.cursor() as cursor:
           cursor.execute("""
             INSERT INTO client_case (client_id, case_title, status, court_date, progress, request_update, description, specialization)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (client_id, case_title, status, court_date, progress, request_update, description, specialization))
        connection.commit()
        connection.close()

        return redirect(url_for('client.client_dashboard'))

    return render_template('client/add_case.html')

# ------------------ LOGOUT ------------------
@client_bp.route("/logout")
def logout():
    session.pop("client_id", None)
    return redirect(url_for("client.login"))

from flask import Flask, render_template, request, redirect, session, url_for
from flask_session import Session
import pymysql
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "court_secret"

# Session & Upload config
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
app.config['UPLOAD_FOLDER'] = os.path.join('static', 'client', 'uploads')
Session(app)

# MySQL connection
mydb = pymysql.connect(
    host='localhost',
    user='root',
    password='',
    database='court',
    cursorclass=pymysql.cursors.DictCursor
)
cursor = mydb.cursor()

# Utility function for file checking
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'png', 'jpg', 'jpeg', 'gif'}

# Home route
@app.route('/')
def home():
    return redirect(url_for("login"))

# Login
@app.route('/client/login', methods=['GET', 'POST'])
def login():
    msg = ""
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        cursor.execute("SELECT * FROM client WHERE email=%s AND password=%s", (email, password))
        user = cursor.fetchone()

        if user:
            session["client_id"] = user["id"]
            return redirect(url_for("index"))  
        else:
            msg = "Invalid email or password"

    return render_template("client/login.html", msg=msg)
    
@app.route('/client/index')
def index():
    if "client_id" not in session:
        return redirect(url_for("login"))

    client_id = session["client_id"]
    cursor.execute("SELECT * FROM client WHERE id=%s", (client_id,))
    client = cursor.fetchone()

    return render_template("client/index.html", client=client)

# Signup
@app.route('/client/signup', methods=['GET', 'POST'])
def signup():
    msg = ""
    if request.method == 'POST':
        data = (
            request.form['f_name'],
            request.form['m_name'],
            request.form['l_name'],
            request.form['email'],
            request.form['gender'],
            request.form['age'],
            request.form['occupation'],
            request.form['address'],
            request.form['city'],
            request.form['state'],
            request.form['phone'],
            request.form['password']
        )
        try:
            query = """
                INSERT INTO client (f_name, m_name, l_name, email, gender, age,
                occupation, address, city, state, phone, password)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(query, data)
            mydb.commit()
            return redirect(url_for('login'))
        except Exception as e:
            msg = f"Error: {str(e)}"
    return render_template('client/signup.html', msg=msg)

# Dashboard
@app.route('/client/client_dashboard')
def client_dashboard():
    if "client_id" not in session:
        return redirect(url_for("login"))

    client_id = session["client_id"]
    cursor.execute("SELECT * FROM client WHERE id=%s", (client_id,))
    client = cursor.fetchone()

    return render_template("client/client_dashboard.html", client=client)

# Edit Profile
@app.route("/client/edit_profile", methods=["GET", "POST"])
def edit_profile():
    if "client_id" not in session:
        return redirect(url_for("login"))

    client_id = session["client_id"]
    if request.method == "POST":
        data = (
            request.form["f_name"], request.form["m_name"], request.form["l_name"],
            request.form["email"], request.form["age"], request.form["phone"],
            request.form["address"], request.form["occupation"],
            request.form["city"], request.form["state"], client_id
        )
        cursor.execute("""
            UPDATE client 
            SET f_name=%s, m_name=%s, l_name=%s, email=%s, age=%s, phone=%s, 
                address=%s, occupation=%s, city=%s, state=%s 
            WHERE id=%s
        """, data)
        mydb.commit()
        return redirect(url_for("edit_profile"))

    cursor.execute("SELECT * FROM client WHERE id=%s", (client_id,))
    client = cursor.fetchone()
    return render_template("client/edit_profile.html", client=client)

# Upload Profile Image
@app.route('/upload_profile_image', methods=['POST'])
def upload_profile_image():
    if 'profile_image' not in request.files:
        return redirect(url_for('edit_profile'))

    file = request.files['profile_image']
    if file.filename == '':
        return redirect(url_for('edit_profile'))

    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        client_id = session.get("client_id")
        if client_id:
            cursor.execute("UPDATE client SET image=%s WHERE id=%s", (filename, client_id))
            mydb.commit()

        return redirect(url_for('edit_profile'))

    return "File not allowed", 400
@app.route('/add_case', methods=['POST'])
def add_case():
    if 'client_id' not in session:
        return redirect(url_for('login'))

    client_id = session['client_id']
    case_title = request.form['case_title']
    description = request.form['description']

    # Default values for other columns
    status = "Pending"
    court_date = None
    progress = "Not Started"
    request_update = ""

    cursor = db.cursor()
    cursor.execute("""
        INSERT INTO cases (client_id, case_title, status, court_date, progress, request_update, description)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """, (client_id, case_title, status, court_date, progress, request_update, description))
    db.commit()
    cursor.close()

    return redirect(url_for('client_dashboard'))  # or wherever your dashboard is

# Logout
@app.route("/logout")
def logout():
    session.pop("client_id", None)
    return redirect(url_for("login"))

if __name__ == "__main__":
    app.run(debug=True)

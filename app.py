from flask import Flask, render_template
from flask_session import Session

# Import blueprints from packages
from client.routes import client_bp
from lawyer.routes import lawyer_bp

app = Flask(__name__, template_folder=".")

app.secret_key = "court_secret"

# Session config
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

# Default home route → Role selection page
@app.route('/')
def home():
    return render_template('role_select.html')

# Register blueprints
app.register_blueprint(client_bp, url_prefix="/client")
app.register_blueprint(lawyer_bp, url_prefix="/lawyer")

if __name__ == "__main__":
    app.run(debug=True)

import os
from dotenv import load_dotenv
from flask import Flask, render_template
from flask_wtf.csrf import CSRFProtect
from routes.auth import auth, role_required
load_dotenv()

app = Flask(__name__)

app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(32)
csrf = CSRFProtect(app)

app.register_blueprint(auth)


@app.route("/")
def home():
    return "Welcome to ChargeSpot!"


@app.route("/driver")
@role_required("Driver")
def driver_dashboard():
    return render_template("dashboard.html", role="Driver")


@app.route("/admin")
@role_required("Administrator")
def admin_dashboard():
    return render_template("dashboard.html", role="Administrator")


if __name__ == "__main__":
    app.run(debug=True)
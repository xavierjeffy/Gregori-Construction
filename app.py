from flask import Flask, render_template, request, redirect, url_for, session, flash
import supabase
from dotenv import load_dotenv
import os
from authlib.integrations.flask_client import OAuth

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "your_secret_key")  # Change to a secure key

load_dotenv()

# Supabase Client Setup
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
supabase_client = supabase.create_client(SUPABASE_URL, SUPABASE_KEY)

# OAuth Configuration
app.config["GITHUB_CLIENT_ID"] = os.getenv("GITHUB_CLIENT_ID")
app.config["GITHUB_CLIENT_SECRET"] = os.getenv("GITHUB_CLIENT_SECRET")

oauth = OAuth(app)
github = oauth.register(
    name="github",
    client_id=app.config["GITHUB_CLIENT_ID"],
    client_secret=app.config["GITHUB_CLIENT_SECRET"],
    access_token_url="https://github.com/login/oauth/access_token",
    authorize_url="https://github.com/login/oauth/authorize",
    api_base_url="https://api.github.com/",
    client_kwargs={"scope": "user:email"},
)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        try:
            auth_response = supabase_client.auth.sign_in_with_password(
                {"email": email, "password": password}
            )
            session["user"] = auth_response.session  # Store session info in Flask
            flash("Login successful!", "success")
            return redirect(url_for("index"))

        except Exception as e:
            flash(f"Login failed: {str(e)}", "danger")

    return render_template("login.html")


@app.route("/login/github")
def login_github():
    return github.authorize_redirect(url_for("auth_callback", _external=True))


@app.route("/auth/callback")
def auth_callback():
    try:
        token = github.authorize_access_token()
        user_info = github.get("user").json()  # Fetch GitHub profile info

        if user_info:
            session["user"] = user_info  # Store GitHub user data in session
            flash("GitHub login successful!", "success")
            return redirect(url_for("index"))
        else:
            flash("GitHub login failed. Please try again.", "danger")

    except Exception as e:
        flash(f"OAuth callback failed: {str(e)}", "danger")

    return redirect(url_for("login"))


@app.route("/logout")
def logout():
    session.pop("user", None)
    flash("Logged out successfully!", "success")
    return redirect(url_for("login"))


@app.route("/")
def index():
    if "user" not in session:
        return redirect(url_for("login"))  # Redirect to login if not authenticated

    # Use session token for authenticated requests
    supabase_client.auth.set_session(session.get("user", {}).get("access_token"))
    equipment_data = supabase_client.table("category").select("*").execute()

    return render_template("index.html", equipment=equipment_data.data)


@app.route("/add_equipment", methods=["POST"])
def add_equipment():
    if "user" not in session:
        return redirect(url_for("login"))  # Ensure user is authenticated

    name = request.form["name"]
    equipment_type = request.form["type"]
    cost = request.form["cost"]

    supabase_client.auth.set_session(session.get("user", {}).get("access_token"))
    # Insert into Supabase table
    supabase_client.table("category").insert(
        {
            "eq_category": name,
            "date_added": equipment_type,
            "description": cost,
        }
    ).execute()

    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)

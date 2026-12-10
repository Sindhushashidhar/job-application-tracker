import os
from datetime import date, datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from database import init_db, get_db

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-key")
init_db()

STATUSES = ["Applied", "Interview", "Offer", "Rejected"]
JOB_TYPES = ["Full-time", "Part-time", "Contract", "Internship"]
WORK_MODES = ["On-site", "Hybrid", "Remote"]


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect("/login")
        return f(*args, **kwargs)
    return wrapper


def days_since(date_text):
    if not date_text:
        return None
    try:
        applied = datetime.strptime(date_text, "%Y-%m-%d").date()
        return (date.today() - applied).days
    except ValueError:
        return None


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        if len(username) < 3 or len(password) < 6:
            flash("Username needs 3+ characters and password needs 6+ characters.", "danger")
            return render_template("register.html")

        conn = get_db()
        existing = conn.execute(
            "SELECT id FROM users WHERE username = ?", (username,)
        ).fetchone()
        if existing:
            conn.close()
            flash("That username is already taken.", "danger")
            return render_template("register.html")

        conn.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, generate_password_hash(password)),
        )
        conn.commit()
        conn.close()
        flash("Account created! Please log in.")
        return redirect("/login")
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect("/")
        flash("Wrong username or password.", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You are logged out.")
    return redirect("/login")


@app.route("/")
@login_required
def home():
    user_id = session["user_id"]
    search = request.args.get("search", "").strip()
    status = request.args.get("status", "")

    query = "SELECT * FROM jobs WHERE user_id = ?"
    params = [user_id]
    if search:
        query += " AND (company LIKE ? OR role LIKE ?)"
        params += [f"%{search}%", f"%{search}%"]
    if status:
        query += " AND status = ?"
        params.append(status)
    query += " ORDER BY date_applied DESC, id DESC"

    conn = get_db()
    rows = conn.execute(query, params).fetchall()
    counts = {}
    for s in STATUSES:
        counts[s] = conn.execute(
            "SELECT COUNT(*) FROM jobs WHERE status = ? AND user_id = ?", (s, user_id)
        ).fetchone()[0]
    total = conn.execute(
        "SELECT COUNT(*) FROM jobs WHERE user_id = ?", (user_id,)
    ).fetchone()[0]
    conn.close()

    jobs = []
    for r in rows:
        job = dict(r)
        job["days"] = days_since(r["date_applied"])
        jobs.append(job)

    return render_template(
        "index.html", jobs=jobs, counts=counts, total=total,
        statuses=STATUSES, search=search, selected=status,
    )


@app.route("/add", methods=["GET", "POST"])
@login_required
def add_job():
    if request.method == "POST":
        f = request.form
        conn = get_db()
        conn.execute(
            """INSERT INTO jobs
               (user_id, company, role, location, date_applied, status, job_type, work_mode, salary)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (session["user_id"], f["company"], f["role"], f["location"],
             f["date_applied"], f["status"], f["job_type"], f["work_mode"], f["salary"]),
        )
        conn.commit()
        conn.close()
        flash("Job saved successfully!")
        return redirect("/")
    return render_template("form.html", job=None, statuses=STATUSES,
                           job_types=JOB_TYPES, work_modes=WORK_MODES, title="Add a Job")


@app.route("/edit/<int:job_id>", methods=["GET", "POST"])
@login_required
def edit_job(job_id):
    conn = get_db()
    if request.method == "POST":
        f = request.form
        conn.execute(
            """UPDATE jobs SET company=?, role=?, location=?, date_applied=?,
               status=?, job_type=?, work_mode=?, salary=? WHERE id=? AND user_id=?""",
            (f["company"], f["role"], f["location"], f["date_applied"],
             f["status"], f["job_type"], f["work_mode"], f["salary"],
             job_id, session["user_id"]),
        )
        conn.commit()
        conn.close()
        flash("Job updated!")
        return redirect("/")

    job = conn.execute(
        "SELECT * FROM jobs WHERE id = ? AND user_id = ?", (job_id, session["user_id"])
    ).fetchone()
    conn.close()
    if job is None:
        return redirect("/")
    return render_template("form.html", job=job, statuses=STATUSES,
                           job_types=JOB_TYPES, work_modes=WORK_MODES, title="Edit Job")


@app.route("/delete/<int:job_id>", methods=["POST"])
@login_required
def delete_job(job_id):
    conn = get_db()
    conn.execute(
        "DELETE FROM jobs WHERE id = ? AND user_id = ?", (job_id, session["user_id"])
    )
    conn.commit()
    conn.close()
    flash("Job deleted.")
    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True)
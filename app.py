from datetime import date, datetime
from flask import Flask, render_template, request, redirect, flash
from database import init_db, get_db

app = Flask(__name__)
app.secret_key = "change-this-later"
init_db()

STATUSES = ["Applied", "Interview", "Offer", "Rejected"]


def days_since(date_text):
    if not date_text:
        return None
    try:
        applied = datetime.strptime(date_text, "%Y-%m-%d").date()
        return (date.today() - applied).days
    except ValueError:
        return None


@app.route("/")
def home():
    search = request.args.get("search", "").strip()
    status = request.args.get("status", "")

    query = "SELECT * FROM jobs WHERE 1=1"
    params = []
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
            "SELECT COUNT(*) FROM jobs WHERE status = ?", (s,)
        ).fetchone()[0]
    total = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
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
def add_job():
    if request.method == "POST":
        f = request.form
        conn = get_db()
        conn.execute(
            """INSERT INTO jobs
               (company, role, location, date_applied, status, job_link, salary, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (f["company"], f["role"], f["location"], f["date_applied"],
             f["status"], f["job_link"], f["salary"], f["notes"]),
        )
        conn.commit()
        conn.close()
        flash("Job saved successfully!")
        return redirect("/")
    return render_template("form.html", job=None, statuses=STATUSES, title="Add a Job")


@app.route("/edit/<int:job_id>", methods=["GET", "POST"])
def edit_job(job_id):
    conn = get_db()
    if request.method == "POST":
        f = request.form
        conn.execute(
            """UPDATE jobs SET company=?, role=?, location=?, date_applied=?,
               status=?, job_link=?, salary=?, notes=? WHERE id=?""",
            (f["company"], f["role"], f["location"], f["date_applied"],
             f["status"], f["job_link"], f["salary"], f["notes"], job_id),
        )
        conn.commit()
        conn.close()
        flash("Job updated!")
        return redirect("/")

    job = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    conn.close()
    if job is None:
        return redirect("/")
    return render_template("form.html", job=job, statuses=STATUSES, title="Edit Job")


@app.route("/delete/<int:job_id>", methods=["POST"])
def delete_job(job_id):
    conn = get_db()
    conn.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
    conn.commit()
    conn.close()
    flash("Job deleted.")
    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True)
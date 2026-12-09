from flask import Flask, render_template, request, redirect, flash
from database import init_db, get_db

app = Flask(__name__)
app.secret_key = "change-this-later"
init_db()

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/add", methods=["GET", "POST"])
def add_job():
    if request.method == "POST":
        company = request.form["company"]
        role = request.form["role"]
        location = request.form["location"]
        date_applied = request.form["date_applied"]
        status = request.form["status"]

        conn = get_db()
        conn.execute(
            "INSERT INTO jobs (company, role, location, date_applied, status) VALUES (?, ?, ?, ?, ?)",
            (company, role, location, date_applied, status),
        )
        conn.commit()
        conn.close()

        flash("Job saved successfully!")
        return redirect("/")
    return render_template("add.html")

if __name__ == "__main__":
    app.run(debug=True)
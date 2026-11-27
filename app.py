import csv, io, sqlite3
from functools import wraps
from flask import (Flask, render_template, request, redirect, url_for,
                   session, flash, Response, g)

app = Flask(__name__)          # static folder "static/" auto-served at /static
app.secret_key = "change-this-secret"
DB = "events.db"
ADMIN_USER, ADMIN_PASS = "admin", "admin123"


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_):
    db = g.pop("db", None)
    if db:
        db.close()


def init_db():
    db = sqlite3.connect(DB)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS events(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL, description TEXT, venue TEXT,
        event_date TEXT, seats INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS registrations(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id INTEGER NOT NULL, name TEXT NOT NULL,
        email TEXT NOT NULL, roll_no TEXT, branch TEXT,
        UNIQUE(event_id, email));
    """)
    if db.execute("SELECT COUNT(*) FROM events").fetchone()[0] == 0:
        db.executemany(
            "INSERT INTO events(title,description,venue,event_date,seats) VALUES(?,?,?,?,?)",
            [("Hackathon 2026", "24 ghante ka coding marathon. Teams of 3, prizes for top 3.", "CS Lab 1", "2026-12-10", 50),
             ("Tech Quiz", "Programming, aptitude aur general tech ka quiz competition.", "Seminar Hall", "2026-12-12", 100),
             ("Web Design Workshop", "HTML, CSS aur JavaScript par hands-on workshop.", "Room 204", "2026-12-15", 40)])
    db.commit()
    db.close()


def admin_required(f):
    @wraps(f)
    def wrap(*a, **k):
        if not session.get("admin"):
            return redirect(url_for("admin_login"))
        return f(*a, **k)
    return wrap


# ---------- Student side ----------
@app.route("/")
def index():
    events = get_db().execute("""
        SELECT e.*, (SELECT COUNT(*) FROM registrations r WHERE r.event_id=e.id) AS taken
        FROM events e ORDER BY event_date""").fetchall()
    return render_template("index.html", events=events)


@app.route("/event/<int:eid>", methods=["GET", "POST"])
def event(eid):
    db = get_db()
    ev = db.execute("SELECT * FROM events WHERE id=?", (eid,)).fetchone()
    if not ev:
        return redirect(url_for("index"))
    taken = db.execute("SELECT COUNT(*) FROM registrations WHERE event_id=?", (eid,)).fetchone()[0]
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        if taken >= ev["seats"]:
            flash("Sorry, seats full ho chuki hain.", "error")
        elif not name or not email:
            flash("Name aur email zaroori hai.", "error")
        else:
            try:
                db.execute("INSERT INTO registrations(event_id,name,email,roll_no,branch) VALUES(?,?,?,?,?)",
                           (eid, name, email, request.form.get("roll_no", "").strip(),
                            request.form.get("branch", "").strip()))
                db.commit()
                flash("Registration successful!", "success")
            except sqlite3.IntegrityError:
                flash("Is email se already register ho chuke ho.", "error")
        return redirect(url_for("event", eid=eid))
    return render_template("event.html", ev=ev, taken=taken)


# ---------- Admin side ----------
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        if request.form["username"] == ADMIN_USER and request.form["password"] == ADMIN_PASS:
            session["admin"] = True
            return redirect(url_for("admin"))
        flash("Galat username ya password.", "error")
    return render_template("admin_login.html")


@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/admin", methods=["GET", "POST"])
@admin_required
def admin():
    db = get_db()
    if request.method == "POST":
        db.execute("INSERT INTO events(title,description,venue,event_date,seats) VALUES(?,?,?,?,?)",
                   (request.form["title"], request.form["description"], request.form["venue"],
                    request.form["event_date"], int(request.form["seats"])))
        db.commit()
        flash("Event add ho gaya!", "success")
        return redirect(url_for("admin"))
    events = db.execute("""
        SELECT e.*, (SELECT COUNT(*) FROM registrations r WHERE r.event_id=e.id) AS taken
        FROM events e ORDER BY event_date""").fetchall()
    return render_template("admin.html", events=events)


@app.route("/admin/event/<int:eid>")
@admin_required
def admin_registrations(eid):
    db = get_db()
    ev = db.execute("SELECT * FROM events WHERE id=?", (eid,)).fetchone()
    regs = db.execute("SELECT * FROM registrations WHERE event_id=?", (eid,)).fetchall()
    return render_template("admin_registrations.html", ev=ev, regs=regs)


@app.route("/admin/event/<int:eid>/csv")
@admin_required
def download_csv(eid):
    regs = get_db().execute(
        "SELECT name,email,roll_no,branch FROM registrations WHERE event_id=?", (eid,)).fetchall()
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["Name", "Email", "Roll No", "Branch"])
    w.writerows([tuple(r) for r in regs])
    return Response(out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=event_{eid}_registrations.csv"})


@app.route("/admin/event/<int:eid>/delete", methods=["POST"])
@admin_required
def delete_event(eid):
    db = get_db()
    db.execute("DELETE FROM registrations WHERE event_id=?", (eid,))
    db.execute("DELETE FROM events WHERE id=?", (eid,))
    db.commit()
    return redirect(url_for("admin"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)

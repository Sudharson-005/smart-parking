from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
import os

app = Flask(__name__)
app.secret_key = "smart_parking_secret_key"

DATABASE = "parking.db"


# ---------------- DATABASE CONNECTION ----------------
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# ---------------- INITIALIZE DATABASE ----------------
def init_db():
    conn = get_db()
    cursor = conn.cursor()

    # Users Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT
        )
    """)

    # Slots Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS slots (
            id INTEGER PRIMARY KEY,
            status TEXT
        )
    """)

    # Booking Requests Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            slot_id INTEGER,
            date TEXT,
            time TEXT,
            payment TEXT,
            status TEXT
        )
    """)

    # Insert 10 parking slots if not exist
    cursor.execute("SELECT COUNT(*) FROM slots")
    count = cursor.fetchone()[0]

    if count == 0:
        for i in range(1, 11):
            cursor.execute(
                "INSERT INTO slots (id, status) VALUES (?, ?)", (i, "Free")
            )

    conn.commit()
    conn.close()
    print("✅ Database & Tables Ready!")


# Run DB setup at start
init_db()


# ---------------- LANDING PAGE ----------------
@app.route("/")
def home():
    return render_template("landing.html")


# ---------------- USER SIGN UP ----------------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO users (username, password) VALUES (?, ?)",
                (username, password),
            )
            conn.commit()
            conn.close()
            return redirect(url_for("login"))
        except:
            conn.close()
            return "⚠ Username already exists!"

    return render_template("signup.html")


# ---------------- USER LOGIN ----------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username, password),
        )
        user = cursor.fetchone()
        conn.close()

        if user:
            session["user"] = username
            return redirect(url_for("user_dashboard"))
        else:
            return "❌ Invalid Username or Password!"

    return render_template("login.html")


# ---------------- ADMIN LOGIN ----------------
@app.route("/admin", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        # Default admin credentials
        if username == "admin" and password == "admin123":
            session["admin"] = True
            return redirect(url_for("admin_dashboard"))
        else:
            return "❌ Invalid Admin Credentials!"

    return render_template("admin_login.html")


# ---------------- USER DASHBOARD ----------------
@app.route("/user")
def user_dashboard():
    if "user" not in session:
        return redirect(url_for("login"))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM slots")
    slots = cursor.fetchall()
    conn.close()

    return render_template("user.html", slots=slots, username=session["user"])


# ---------------- BOOK SLOT REQUEST ----------------
@app.route("/book_slot", methods=["POST"])
def book_slot():
    if "user" not in session:
        return redirect(url_for("login"))

    slot_id = request.form["slot_id"]
    date = request.form["date"]
    time = request.form["time"]
    payment = request.form["payment"]
    username = session["user"]

    conn = get_db()
    cursor = conn.cursor()

    # Check if slot already occupied
    cursor.execute("SELECT status FROM slots WHERE id=?", (slot_id,))
    slot = cursor.fetchone()

    if slot["status"] == "Occupied":
        conn.close()
        return "❌ Slot already occupied! Choose another slot."

    # Insert booking request (Pending)
    cursor.execute(
        """
        INSERT INTO requests (username, slot_id, date, time, payment, status)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (username, slot_id, date, time, payment, "Pending"),
    )

    conn.commit()
    conn.close()

    print("✅ Request Sent to Admin!")  # Debug line
    return redirect(url_for("user_dashboard"))


# ---------------- ADMIN DASHBOARD ----------------
@app.route("/admin_dashboard")
def admin_dashboard():
    if "admin" not in session:
        return redirect(url_for("admin_login"))

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM requests ORDER BY id DESC")
    requests_data = cursor.fetchall()

    cursor.execute("SELECT * FROM slots")
    slots = cursor.fetchall()

    conn.close()

    return render_template(
        "admin.html", requests=requests_data, slots=slots
    )


# ---------------- APPROVE REQUEST ----------------
@app.route("/approve/<int:request_id>")
def approve_request(request_id):
    if "admin" not in session:
        return redirect(url_for("admin_login"))

    conn = get_db()
    cursor = conn.cursor()

    # Get slot id
    cursor.execute(
        "SELECT slot_id FROM requests WHERE id=?", (request_id,)
    )
    req = cursor.fetchone()

    if req:
        slot_id = req["slot_id"]

        # Mark slot occupied
        cursor.execute(
            "UPDATE slots SET status='Occupied' WHERE id=?", (slot_id,)
        )

        # Update request status
        cursor.execute(
            "UPDATE requests SET status='Approved' WHERE id=?", (request_id,)
        )

    conn.commit()
    conn.close()

    return redirect(url_for("admin_dashboard"))


# ---------------- REJECT REQUEST ----------------
@app.route("/reject/<int:request_id>")
def reject_request(request_id):
    if "admin" not in session:
        return redirect(url_for("admin_login"))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE requests SET status='Rejected' WHERE id=?", (request_id,)
    )
    conn.commit()
    conn.close()

    return redirect(url_for("admin_dashboard"))


# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


# ---------------- RUN APP ----------------
if __name__ == "__main__":
    app.run(debug=True)
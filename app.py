from flask import Flask, render_template, request, redirect, send_from_directory, send_file
import sqlite3
import os
from datetime import datetime
from reportlab.pdfgen import canvas

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


def get_db():
    return sqlite3.connect("data.db")


# CREATE TABLES
conn = get_db()
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS sites(
id INTEGER PRIMARY KEY AUTOINCREMENT,
name TEXT,
location TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS materials(
id INTEGER PRIMARY KEY AUTOINCREMENT,
site_id INTEGER,
shop TEXT,
material TEXT,
qty INTEGER,
unit TEXT,
price INTEGER,
status TEXT,
date_time TEXT,
bill TEXT
)
""")

conn.commit()
conn.close()


@app.route("/")
def dashboard():

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM sites")
    sites = cursor.fetchall()

    conn.close()

    return render_template("dashboard.html", sites=sites)


@app.route("/add_site", methods=["POST"])
def add_site():

    name = request.form["site_name"]
    location = request.form["location"]

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("INSERT INTO sites (name,location) VALUES (?,?)", (name, location))

    conn.commit()
    conn.close()

    return redirect("/")


@app.route("/site/<int:id>")
def site(id):

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM materials WHERE site_id=?", (id,))
    data = cursor.fetchall()

    cursor.execute("SELECT SUM(price) FROM materials WHERE site_id=?", (id,))
    total = cursor.fetchone()[0]

    if total is None:
        total = 0

    conn.close()

    return render_template("site.html", data=data, site_id=id, total=total)


@app.route("/add/<int:id>", methods=["POST"])
def add(id):

    shop = request.form["shop"]
    material = request.form["material"]
    qty = int(request.form["qty"])
    unit = request.form["unit"]
    price = int(request.form["price"])
    status = request.form["status"]

    total = qty * price
    date_time = datetime.now().strftime("%d-%m-%Y %H:%M")

    bill_file = request.files["bill"]
    filename = ""

    if bill_file and bill_file.filename != "":
        filename = bill_file.filename
        bill_file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO materials
    (site_id,shop,material,qty,unit,price,status,date_time,bill)
    VALUES (?,?,?,?,?,?,?,?,?)
    """, (id, shop, material, qty, unit, total, status, date_time, filename))

    conn.commit()
    conn.close()

    return redirect(f"/site/{id}")


@app.route("/delete/<int:id>/<int:site_id>")
def delete(id, site_id):

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM materials WHERE id=?", (id,))

    conn.commit()
    conn.close()

    return redirect(f"/site/{site_id}")


# PDF REPORT
@app.route("/report/<int:site_id>")
def report(site_id):

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM materials WHERE site_id=?", (site_id,))
    data = cursor.fetchall()

    file = f"report_{site_id}.pdf"

    c = canvas.Canvas(file)

    y = 800
    c.drawString(50, y, "Site Material Report")

    y -= 40

    for row in data:

        text = f"{row[3]} | {row[4]} {row[5]} | ₹{row[6]} | {row[7]}"
        c.drawString(50, y, text)

        y -= 20

    c.save()

    return send_file(file, as_attachment=True)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
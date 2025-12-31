from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import mysql

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        email = request.form["email"]
        password = generate_password_hash(request.form["password"])

        cur = mysql.connection.cursor()
        cur.execute(
            "INSERT INTO users (username, email, password) VALUES (%s, %s, %s)",
            (username, email, password)
        )
        mysql.connection.commit()
        cur.close()

        flash("Registrasi berhasil!")
        return redirect(url_for("auth.login"))

    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password_input = request.form["password"]

        cur = mysql.connection.cursor()
        cur.execute(
            "SELECT user_id, password, role FROM users WHERE username=%s",
            (username,)
        )
        user = cur.fetchone()
        cur.close()

        if user and check_password_hash(user[1], password_input):
            session["user_id"] = user[0]
            session["username"] = username
            session["role"] = user[2]
            return redirect(url_for("shop.index"))

        flash("Username atau password salah!")

    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("shop.index"))

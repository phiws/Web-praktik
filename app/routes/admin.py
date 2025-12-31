from flask import Blueprint, render_template, redirect, url_for, flash, session, request
from app.extensions import mysql

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

def admin_required():
    return "user_id" in session and session.get("role") == "admin"

@admin_bp.route("/products")
def products():
    if not admin_required():
        flash("Akses ditolak", "danger")
        return redirect(url_for("auth.login"))

    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM products")
    products = cur.fetchall()
    cur.close()

    return render_template("admin/products.html", products=products)

@admin_bp.route("/products/add", methods=["GET", "POST"])
def add_product():
    if not admin_required():
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        name = request.form["name"]
        price = request.form["price"]
        stock = request.form["stock"]
        image = request.form["image"]
        description = request.form.get("description")

        cur = mysql.connection.cursor()
        cur.execute("""
            INSERT INTO products
            (name, price, stock, image, description)
            VALUES (%s, %s, %s, %s, %s)
        """, (name, price, stock, image, description))
        mysql.connection.commit()
        cur.close()

        flash("Produk berhasil ditambahkan", "success")
        return redirect(url_for("admin.products"))

    return render_template("admin/add_product.html")

@admin_bp.route("/products/delete/<int:product_id>")
def delete_product(product_id):
    if not admin_required():
        return redirect(url_for("auth.login"))

    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM products WHERE product_id = %s", (product_id,))
    mysql.connection.commit()
    cur.close()

    flash("Produk berhasil dihapus", "success")
    return redirect(url_for("admin.products"))

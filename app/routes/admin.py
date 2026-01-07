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



# Tambah produk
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
        category = request.form.get("category", "lainnya")  # Tambah ini

        cur = mysql.connection.cursor()
        cur.execute("""
            INSERT INTO products
            (name, price, stock, image, description, category)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (name, price, stock, image, description, category))  # Tambah category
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



# Produk lainnya
@admin_bp.route("/products/edit/<int:product_id>", methods=["GET", "POST"])
def edit_product(product_id):
    if not admin_required():
        flash("Akses ditolak", "danger")
        return redirect(url_for("auth.login"))

    cur = mysql.connection.cursor()
    
    if request.method == "POST":
        name = request.form["name"]
        price = request.form["price"]
        stock = request.form["stock"]
        image = request.form["image"]
        description = request.form.get("description")
        category = request.form.get("category", "lainnya")  # Tambah field kategori

        cur.execute("""
            UPDATE products 
            SET name = %s, price = %s, stock = %s, image = %s, 
                description = %s, category = %s
            WHERE product_id = %s
        """, (name, price, stock, image, description, category, product_id))
        mysql.connection.commit()
        flash("Produk berhasil diperbarui", "success")
        return redirect(url_for("admin.products"))
    else:
        # Get product data for editing
        cur.execute("SELECT * FROM products WHERE product_id = %s", (product_id,))
        product = cur.fetchone()
        cur.close()
        
        if not product:
            flash("Produk tidak ditemukan", "danger")
            return redirect(url_for("admin.products"))
        
        return render_template("admin/edit_product.html", product=product)



@admin_bp.route("/api/products/<int:product_id>")
def api_product_detail(product_id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM products WHERE product_id = %s", (product_id,))
    product = cur.fetchone()
    cur.close()
    
    if product:
        return {
            'product_id': product[0],
            'name': product[1],
            'price': product[2],
            'stock': product[3],
            'image': product[4],
            'description': product[5],
            'category': product[6] if len(product) > 6 else 'lainnya'
        }
    return {'error': 'Product not found'}, 404
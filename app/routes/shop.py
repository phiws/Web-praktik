from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from app.extensions import mysql

shop_bp = Blueprint("shop", __name__)

@shop_bp.route("/")
def index():
    cur = mysql.connection.cursor()

    cur.execute("SELECT * FROM products WHERE category='promo'")
    promo_products = cur.fetchall()

    cur.execute("SELECT * FROM products WHERE category='peak'")
    peak_products = cur.fetchall()

    cur.close()

    return render_template(
        "index.html",
        promo_products=promo_products,
        peak_products=peak_products
    )



@shop_bp.route('/produk-lainnya')
def produk_lainnya():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM products")
    products = cur.fetchall()
    cur.close()
    
    # Debug: Tampilkan struktur data
    for i, p in enumerate(products):
        print(f"Product {i}: {p}")
    
    return render_template('produk-lainnya.html', products=products)


# ==============================
# ADD TO CART
# ==============================
@shop_bp.route("/add_to_cart", methods=["POST"])
def add_to_cart():
    if "user_id" not in session:
        return jsonify({"success": False, "message": "Harus login dulu"})

    data = request.get_json()
    product_id = data["product_id"]
    user_id = session["user_id"]

    cur = mysql.connection.cursor()
    cur.execute("SELECT cart_id FROM carts WHERE user_id=%s", (user_id,))
    cart = cur.fetchone()

    if not cart:
        cur.execute("INSERT INTO carts (user_id) VALUES (%s)", (user_id,))
        mysql.connection.commit()
        cart_id = cur.lastrowid
    else:
        cart_id = cart[0]

    cur.execute("""
        SELECT cart_item_id FROM cart_items
        WHERE cart_id=%s AND product_id=%s
    """, (cart_id, product_id))
    item = cur.fetchone()

    if item:
        cur.execute("""
            UPDATE cart_items SET quantity = quantity + 1
            WHERE cart_item_id=%s
        """, (item[0],))
    else:
        cur.execute("""
            INSERT INTO cart_items (cart_id, product_id, quantity)
            VALUES (%s, %s, 1)
        """, (cart_id, product_id))

    mysql.connection.commit()

    cur.execute("SELECT SUM(quantity) FROM cart_items WHERE cart_id=%s", (cart_id,))
    count = cur.fetchone()[0] or 0
    session["cart_total"] = count

    cur.close()
    return jsonify({"success": True, "cartCount": count})

# ==============================
# REMOVE FROM CART
# ==============================
@shop_bp.route("/remove_from_cart", methods=["POST"])
def remove_from_cart():
    if "user_id" not in session:
        return jsonify({"success": False})

    data = request.get_json()
    product_id = data["product_id"]
    user_id = session["user_id"]

    cur = mysql.connection.cursor()
    cur.execute("SELECT cart_id FROM carts WHERE user_id=%s", (user_id,))
    cart = cur.fetchone()

    if not cart:
        return jsonify({"success": False})

    cart_id = cart[0]

    cur.execute("""
        DELETE FROM cart_items
        WHERE cart_id=%s AND product_id=%s
    """, (cart_id, product_id))

    mysql.connection.commit()

    cur.execute("SELECT SUM(quantity) FROM cart_items WHERE cart_id=%s", (cart_id,))
    count = cur.fetchone()[0] or 0
    session["cart_total"] = count

    cur.close()
    return jsonify({"success": True, "cartCount": count})


# ==============================
# CART PAGE
# ==============================
@shop_bp.route("/cart")
def cart():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    user_id = session["user_id"]
    cur = mysql.connection.cursor()
    cur.execute("SELECT cart_id FROM carts WHERE user_id=%s", (user_id,))
    cart = cur.fetchone()

    if not cart:
        return render_template("cart.html", items=[], total=0)

    cart_id = cart[0]

    cur.execute("""
        SELECT p.product_id, p.name, p.price, p.image, ci.quantity
        FROM cart_items ci
        JOIN products p ON ci.product_id = p.product_id
        WHERE ci.cart_id=%s
    """, (cart_id,))

    rows = cur.fetchall()
    cur.close()

    items = []
    total = 0

    for pid, name, price, image, qty in rows:
        total += price * qty
        items.append({
            "product_id": pid,
            "name": name,
            "price": price,
            "image": image,
            "qty": qty
        })

    return render_template("cart.html", items=items, total=total)


# # ==============================
# #      BELI LANGSUNG
# # ==============================
@shop_bp.route("/checkout")
def checkout():
    if "user_id" not in session:
        flash("Silakan login terlebih dahulu untuk membeli produk.")
        return redirect(url_for("auth.login"))
    product_id = request.args.get("product_id", type=int)
    if not product_id:
        return redirect(url_for("shop.index"))

    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT product_id, name, price, stock, image, description,
               discount_price, is_discount
        FROM products
        WHERE product_id=%s
    """, (product_id,))
    row = cur.fetchone()
    cur.close()

    if not row:
        flash("Produk tidak ditemukan.")
        return redirect(url_for("shop.index"))


    # UBAH KE DICTIONARY
    product = {
        "product_id": row[0],
        "name": row[1],
        "price": row[2],
        "stock": row[3],
        "image": row[4],
        "description": row[5],
        "discount_price": row[6],
        "is_discount": row[7],
    }

    # Hitung total
    if product["is_discount"] and product["discount_price"]:
        total = product["discount_price"]
    else:
        total = product["price"]

    PAYMENT_METHODS = [
        ("bank_transfer", "Transfer Bank"),
        ("ewallet", "E-Wallet"),
        ("cod", "COD"),
    ]

    return render_template(
        "checkout.html",
        product=product,
        total=total,
        buy_now=True,
        PAYMENT_METHODS=PAYMENT_METHODS
    )


# ==============================
# API PRODUCT DETAIL
# ==============================
@shop_bp.route("/api/product/<int:product_id>")
def api_product(product_id):
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT product_id, name, price, image, description
        FROM products WHERE product_id=%s
    """, (product_id,))
    row = cur.fetchone()
    cur.close()

    if not row:
        return jsonify({"error": "Produk tidak ditemukan"}), 404

    return jsonify({
        "product_id": row[0],
        "name": row[1],
        "price": int(row[2]),
        "image": row[3],
        "description": row[4]
    })



# ==============================
# PROCESS CHECKOUT (FINAL)
# ==============================
@shop_bp.route("/process_checkout", methods=["POST"])
def process_checkout():
    if "user_id" not in session:
        flash("Silakan login terlebih dahulu.")
        return redirect(url_for("auth.login"))

    payment_method = request.form.get("payment_method")
    if not payment_method:
        flash("Pilih metode pembayaran.")
        return redirect(url_for("shop.index"))

    user_id = session["user_id"]
    cur = mysql.connection.cursor()

    # ======================
    # AMBIL CART
    # ======================
    cur.execute("SELECT cart_id FROM carts WHERE user_id=%s", (user_id,))
    cart = cur.fetchone()

    if not cart:
        flash("Keranjang kosong.")
        return redirect(url_for("shop.cart"))

    cart_id = cart[0]

    # ======================
    # AMBIL ITEM CART
    # ======================
    cur.execute("""
        SELECT ci.product_id, ci.quantity, p.price
        FROM cart_items ci
        JOIN products p ON ci.product_id = p.product_id
        WHERE ci.cart_id=%s
    """, (cart_id,))
    items = cur.fetchall()

    if not items:
        flash("Keranjang kosong.")
        return redirect(url_for("shop.cart"))

    # HITUNG TOTAL
    total = sum(qty * price for _, qty, price in items)

    # BUAT ORDER
    cur.execute("""
        INSERT INTO orders (user_id, total, status)
        VALUES (%s, %s, 'paid')
    """, (user_id, total))
    order_id = cur.lastrowid


    # ORDER ITEMS + UPDATE STOK
    for product_id, qty, price in items:
        subtotal = qty * price

        cur.execute("""
            INSERT INTO order_items (order_id, product_id, quantity, subtotal)
            VALUES (%s, %s, %s, %s)
        """, (order_id, product_id, qty, subtotal))

        cur.execute("""
            UPDATE products
            SET stock = stock - %s
            WHERE product_id = %s
        """, (qty, product_id))

    # ======================
    # KOSONGKAN CART
    # ======================
    cur.execute("DELETE FROM cart_items WHERE cart_id=%s", (cart_id,))
    cur.execute("DELETE FROM carts WHERE cart_id=%s", (cart_id,))

    mysql.connection.commit()
    cur.close()

    session["cart_total"] = 0
    flash("Pembayaran berhasil! Pesanan Anda sedang diproses.", "success")
    return redirect(url_for("shop.index"))



# ==============================
# PROCESS CHECKOUT CART

@shop_bp.route("/checkout-cart")
def checkout_cart():
    if "user_id" not in session:
        flash("Silakan login terlebih dahulu.")
        return redirect(url_for("auth.login"))

    user_id = session["user_id"]
    cur = mysql.connection.cursor()

    cur.execute("""
        SELECT p.product_id, p.name, p.image, ci.quantity, p.price
        FROM cart_items ci
        JOIN products p ON ci.product_id = p.product_id
        JOIN carts c ON ci.cart_id = c.cart_id
        WHERE c.user_id = %s
    """, (user_id,))
    items = cur.fetchall()

    if not items:
        flash("Keranjang kosong.")
        return redirect(url_for("shop.cart"))

    total = sum(item[3] * item[4] for item in items)

    cur.close()

    PAYMENT_METHODS = [
        ("bank_transfer", "Transfer Bank"),
        ("ewallet", "E-Wallet"),
        ("cod", "COD"),
    ]

    return render_template(
        "checkout_cart.html",
        items=items,
        total=total,
        PAYMENT_METHODS=PAYMENT_METHODS
    )

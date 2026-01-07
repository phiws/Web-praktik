from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from app.extensions import mysql

shop_bp = Blueprint("shop", __name__)

@shop_bp.route("/")
def index():
    cur = mysql.connection.cursor()

    # Ambil produk dengan kategori promo dan peak
    cur.execute("SELECT * FROM products WHERE category IN ('promo', 'peak')")
    promo_products = [p for p in cur.fetchall() if p[8] == 'promo'] if cur.rowcount > 0 else []
    
    cur.execute("SELECT * FROM products WHERE category = 'lainnya' LIMIT 4")
    lainnya_products = cur.fetchall()
    
    # Jika kategori 'promo' dan 'peak' tidak ada, ambil beberapa produk terbaru
    if not promo_products:
        cur.execute("SELECT * FROM products ORDER BY product_id DESC LIMIT 4")
        promo_products = cur.fetchall()

    cur.close()

    return render_template(
        "index.html",
        promo_products=promo_products,
        lainnya_products=lainnya_products
    )

@shop_bp.route('/produk-lainnya')
def produk_lainnya():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM products")
    products = cur.fetchall()
    cur.close()
    
    # Debug: Tampilkan struktur data
    for i, p in enumerate(products[:3]):  # Limit debug output
        print(f"Product {i}: {p}")
    
    return render_template('produk-lainnya.html', products=products)

# ==============================
# ADD TO CART (Struktur Baru)
# ==============================
@shop_bp.route("/add_to_cart", methods=["POST"])
def add_to_cart():
    if "user_id" not in session:
        return jsonify({"success": False, "message": "Harus login dulu"})

    data = request.get_json()
    product_id = data["product_id"]
    user_id = session["user_id"]
    quantity = data.get("quantity", 1)

    cur = mysql.connection.cursor()
    
    # Cek apakah produk sudah ada di cart user
    cur.execute("""
        SELECT cart_id, quantity FROM cart 
        WHERE user_id=%s AND product_id=%s
    """, (user_id, product_id))
    
    existing_item = cur.fetchone()
    
    if existing_item:
        # Update quantity jika sudah ada
        new_quantity = existing_item[1] + quantity
        cur.execute("""
            UPDATE cart SET quantity = %s 
            WHERE cart_id = %s
        """, (new_quantity, existing_item[0]))
    else:
        # Tambah item baru ke cart
        cur.execute("""
            INSERT INTO cart (user_id, product_id, quantity) 
            VALUES (%s, %s, %s)
        """, (user_id, product_id, quantity))
    
    mysql.connection.commit()

    # Hitung total item di cart
    cur.execute("SELECT SUM(quantity) FROM cart WHERE user_id=%s", (user_id,))
    count = cur.fetchone()[0] or 0
    session["cart_total"] = count

    cur.close()
    return jsonify({"success": True, "cartCount": count, "message": "Produk ditambahkan ke keranjang"})

# ==============================
# REMOVE FROM CART (Struktur Baru)
# ==============================
@shop_bp.route("/remove_from_cart", methods=["POST"])
def remove_from_cart():
    if "user_id" not in session:
        return jsonify({"success": False})

    data = request.get_json()
    product_id = data["product_id"]
    user_id = session["user_id"]

    cur = mysql.connection.cursor()
    
    # Hapus item dari cart
    cur.execute("""
        DELETE FROM cart
        WHERE user_id=%s AND product_id=%s
    """, (user_id, product_id))

    mysql.connection.commit()

    # Hitung total item di cart
    cur.execute("SELECT SUM(quantity) FROM cart WHERE user_id=%s", (user_id,))
    count = cur.fetchone()[0] or 0
    session["cart_total"] = count

    cur.close()
    return jsonify({"success": True, "cartCount": count})

# ==============================
# UPDATE CART QUANTITY
# ==============================
@shop_bp.route("/update_cart_quantity", methods=["POST"])
def update_cart_quantity():
    if "user_id" not in session:
        return jsonify({"success": False, "message": "Harus login dulu"})

    data = request.get_json()
    product_id = data["product_id"]
    quantity = data["quantity"]
    user_id = session["user_id"]

    if quantity < 1:
        # Jika quantity 0 atau negatif, hapus dari cart
        cur = mysql.connection.cursor()
        cur.execute("DELETE FROM cart WHERE user_id=%s AND product_id=%s", (user_id, product_id))
    else:
        # Update quantity
        cur = mysql.connection.cursor()
        cur.execute("""
            UPDATE cart SET quantity = %s 
            WHERE user_id=%s AND product_id=%s
        """, (quantity, user_id, product_id))
    
    mysql.connection.commit()

    # Hitung total item di cart
    cur.execute("SELECT SUM(quantity) FROM cart WHERE user_id=%s", (user_id,))
    count = cur.fetchone()[0] or 0
    session["cart_total"] = count

    # Hitung subtotal untuk produk ini
    cur.execute("""
        SELECT p.price, p.discount_price, p.is_discount, c.quantity
        FROM cart c
        JOIN products p ON c.product_id = p.product_id
        WHERE c.user_id=%s AND c.product_id=%s
    """, (user_id, product_id))
    
    item = cur.fetchone()
    if item:
        price = item[1] if item[2] and item[1] else item[0]  # discount_price jika ada
        subtotal = price * item[3]
    else:
        subtotal = 0
    
    cur.close()
    
    return jsonify({
        "success": True, 
        "cartCount": count,
        "subtotal": subtotal
    })

# ==============================
# CART PAGE (Struktur Baru)
# ==============================
@shop_bp.route("/cart")
def cart():
    if "user_id" not in session:
        flash("Silakan login terlebih dahulu", "warning")
        return redirect(url_for("auth.login"))

    user_id = session["user_id"]
    cur = mysql.connection.cursor()
    
    cur.execute("""
        SELECT c.cart_id, c.quantity, 
               p.product_id, p.name, p.price, p.image, 
               p.stock, p.discount_price, p.is_discount
        FROM cart c
        JOIN products p ON c.product_id = p.product_id
        WHERE c.user_id = %s
        ORDER BY c.created_at DESC
    """, (user_id,))

    items = cur.fetchall()
    
    # Hitung total
    total = 0
    cart_items = []
    
    for item in items:
        cart_id, quantity, product_id, name, price, image, stock, discount_price, is_discount = item
        
        # Gunakan harga diskon jika tersedia
        final_price = discount_price if is_discount and discount_price else price
        subtotal = final_price * quantity
        total += subtotal
        
        cart_items.append({
            "cart_id": cart_id,
            "product_id": product_id,
            "name": name,
            "price": price,
            "final_price": final_price,
            "image": image,
            "quantity": quantity,
            "stock": stock,
            "subtotal": subtotal,
            "has_discount": is_discount and discount_price is not None,
            "discount_price": discount_price
        })

    cur.close()
    
    # Update session cart total
    session["cart_total"] = sum(item["quantity"] for item in cart_items)
    
    return render_template("cart.html", items=cart_items, total=total)

# ==============================
# CHECKOUT (BELI LANGSUNG)
# ==============================
@shop_bp.route("/checkout")
def checkout():
    if "user_id" not in session:
        flash("Silakan login terlebih dahulu untuk membeli produk.", "warning")
        return redirect(url_for("auth.login"))
    
    product_id = request.args.get("product_id", type=int)
    if not product_id:
        return redirect(url_for("shop.index"))

    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT product_id, name, price, stock, image, description,
               discount_price, is_discount, category
        FROM products
        WHERE product_id=%s
    """, (product_id,))
    row = cur.fetchone()
    cur.close()

    if not row:
        flash("Produk tidak ditemukan.", "danger")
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
        "category": row[8]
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
        quantity=1,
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
        SELECT product_id, name, price, image, description, 
               discount_price, is_discount, category, stock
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
        "description": row[4],
        "discount_price": row[5] if row[5] else None,
        "is_discount": bool(row[6]),
        "category": row[7],
        "stock": row[8]
    })

# ==============================
# PROCESS CHECKOUT CART (Struktur Baru)
# ==============================
@shop_bp.route("/process_checkout_cart", methods=["POST"])
def process_checkout_cart():
    if "user_id" not in session:
        flash("Silakan login terlebih dahulu.", "warning")
        return redirect(url_for("auth.login"))

    user_id = session["user_id"]
    payment_method = request.form.get("payment_method")
    shipping_address = request.form.get("shipping_address", "")
    
    if not payment_method:
        flash("Pilih metode pembayaran.", "danger")
        return redirect(url_for("shop.checkout_cart"))

    cur = mysql.connection.cursor()
    
    try:
        # Ambil semua item dari cart user
        cur.execute("""
            SELECT c.cart_id, c.product_id, c.quantity, 
                   p.price, p.discount_price, p.is_discount, p.stock
            FROM cart c
            JOIN products p ON c.product_id = p.product_id
            WHERE c.user_id = %s
        """, (user_id,))
        
        cart_items = cur.fetchall()
        
        if not cart_items:
            flash("Keranjang belanja kosong.", "warning")
            return redirect(url_for("shop.cart"))
        
        # Proses checkout untuk setiap item
        total_amount = 0
        
        for item in cart_items:
            cart_id, product_id, quantity, price, discount_price, is_discount, stock = item
            
            # Cek stok
            if quantity > stock:
                flash(f'Stok produk {product_id} tidak mencukupi', "danger")
                return redirect(url_for("shop.cart"))
            
            # Harga yang digunakan
            final_price = discount_price if is_discount and discount_price else price
            subtotal = final_price * quantity
            total_amount += subtotal
            
            # Buat order untuk setiap item
            cur.execute("""
                INSERT INTO `order` 
                (user_id, product_id, quantity, price, subtotal, status) 
                VALUES (%s, %s, %s, %s, %s, 'pending')
            """, (user_id, product_id, quantity, final_price, subtotal))
            
            # Kurangi stok produk
            cur.execute("""
                UPDATE products SET stock = stock - %s 
                WHERE product_id = %s AND stock >= %s
            """, (quantity, product_id, quantity))
            
            # Hapus dari cart
            cur.execute("DELETE FROM cart WHERE cart_id = %s", (cart_id,))
        
        # Buat ringkasan order
        order_summary = {
            "total_amount": total_amount,
            "item_count": len(cart_items),
            "payment_method": payment_method,
            "shipping_address": shipping_address
        }
        
        mysql.connection.commit()
        
        # Update session cart total
        session["cart_total"] = 0
        
        flash(f"Checkout berhasil! Total pembayaran: Rp {total_amount:,}", "success")
        return redirect(url_for("shop.order_success", order_id=cur.lastrowid, source="cart"))



        
    except Exception as e:
        mysql.connection.rollback()
        flash(f"Terjadi error: {str(e)}", "danger")
        return redirect(url_for("shop.cart"))
    finally:
        cur.close()

# ==============================
# PROCESS CHECKOUT (BELI LANGSUNG - Struktur Baru)
# ==============================
@shop_bp.route("/process_checkout", methods=["POST"])
def process_checkout():
    if "user_id" not in session:
        flash("Silakan login terlebih dahulu.", "warning")
        return redirect(url_for("auth.login"))

    user_id = session["user_id"]
    product_id = request.form.get("product_id")
    quantity = request.form.get("quantity", 1, type=int)
    payment_method = request.form.get("payment_method")
    
    if not all([product_id, payment_method]):
        flash("Data tidak lengkap.", "danger")
        return redirect(request.referrer or url_for("shop.index"))

    cur = mysql.connection.cursor()
    
    try:
        # Ambil detail produk
        cur.execute("""
            SELECT price, discount_price, is_discount, stock, name
            FROM products WHERE product_id = %s
        """, (product_id,))
        
        product = cur.fetchone()
        if not product:
            flash("Produk tidak ditemukan.", "danger")
            return redirect(url_for("shop.index"))
        
        price, discount_price, is_discount, stock, product_name = product
        
        # Cek stok
        if quantity > stock:
            flash(f'Stok produk {product_name} tidak mencukupi', "danger")
            return redirect(url_for("shop.checkout", product_id=product_id))
        
        # Harga yang digunakan
        final_price = discount_price if is_discount and discount_price else price
        subtotal = final_price * quantity
        
        # Buat order
        cur.execute("""
            INSERT INTO `order` 
            (user_id, product_id, quantity, price, subtotal, status) 
            VALUES (%s, %s, %s, %s, %s, 'pending')
        """, (user_id, product_id, quantity, final_price, subtotal))
        
        order_id = cur.lastrowid
        
        # Kurangi stok produk
        cur.execute("""
            UPDATE products SET stock = stock - %s 
            WHERE product_id = %s
        """, (quantity, product_id))
        
        mysql.connection.commit()
        
        flash(f"Pembelian berhasil! Total: Rp {subtotal:,}", "success")
        return redirect(url_for("shop.order_success", order_id=order_id, source="buy_now"))


        
    except Exception as e:
        mysql.connection.rollback()
        flash(f"Terjadi error: {str(e)}", "danger")
        return redirect(request.referrer or url_for("shop.index"))
    finally:
        cur.close()

# ==============================
# CHECKOUT CART PAGE
@shop_bp.route("/checkout-cart")
def checkout_cart():
    if "user_id" not in session:
        flash("Silakan login terlebih dahulu.", "warning")
        return redirect(url_for("auth.login"))

    user_id = session["user_id"]
    cur = mysql.connection.cursor()

    cur.execute("""
        SELECT p.product_id, p.name, p.image, c.quantity, 
               p.price, p.discount_price, p.is_discount
        FROM cart c
        JOIN products p ON c.product_id = p.product_id
        WHERE c.user_id = %s
    """, (user_id,))
    
    items = cur.fetchall()

    if not items:
        flash("Keranjang kosong.", "warning")
        return redirect(url_for("shop.cart"))

    # Hitung total
    total = 0
    cart_items = []
    
    for item in items:
        product_id, name, image, quantity, price, discount_price, is_discount = item
        
        # Gunakan harga diskon jika tersedia
        final_price = discount_price if is_discount and discount_price else price
        subtotal = final_price * quantity
        total += subtotal
        
        cart_items.append({
            "product_id": product_id,
            "name": name,
            "image": image,
            "quantity": quantity,
            "price": price,
            "final_price": final_price,
            "subtotal": subtotal,
            "has_discount": is_discount and discount_price is not None
        })

    cur.close()

    PAYMENT_METHODS = [
        ("bank_transfer", "Transfer Bank"),
        ("ewallet", "E-Wallet"),
        ("cod", "COD"),
    ]

    return render_template(
        "checkout_cart.html",
        items=cart_items,
        total=total,
        PAYMENT_METHODS=PAYMENT_METHODS
    )


# ORDER SUCCESS
@shop_bp.route("/order/success/<int:order_id>")
def order_success(order_id):
    if "user_id" not in session:
        flash("Silakan login terlebih dahulu.", "warning")
        return redirect(url_for("auth.login"))

    source = request.args.get("source", "cart")  # default cart
    user_id = session["user_id"]
    cur = mysql.connection.cursor()

    cur.execute("""
        SELECT o.order_id, o.product_id, o.quantity, o.price, o.subtotal,
               o.status, o.created_at, p.name, p.image, p.category
        FROM `order` o
        JOIN products p ON o.product_id = p.product_id
        WHERE o.order_id = %s AND o.user_id = %s
    """, (order_id, user_id))
    
    order_items = cur.fetchall()

    if not order_items:
        flash("Order tidak ditemukan.", "danger")
        return redirect(url_for("shop.index"))

    total = sum(item[4] for item in order_items)
    cur.close()


    if source == "buy_now":
        flash("Pembelian berhasil 🎉", "success")
        return redirect(url_for("shop.index"))


    return render_template(
        "order_success.html",
        order_id=order_id,
        order_items=order_items,
        total=total
    )



# VIEW ORDERS
@shop_bp.route("/orders")
def view_orders():
    if "user_id" not in session:
        flash("Silakan login terlebih dahulu.", "warning")
        return redirect(url_for("auth.login"))

    user_id = session["user_id"]
    cur = mysql.connection.cursor()
    
    cur.execute("""
        SELECT o.order_id, o.product_id, o.quantity, o.price, o.subtotal,
               o.status, o.created_at, p.name, p.image
        FROM `order` o
        JOIN products p ON o.product_id = p.product_id
        WHERE o.user_id = %s
        ORDER BY o.created_at DESC
    """, (user_id,))
    
    orders = cur.fetchall()
    
    order_groups = {}
    for order in orders:
        order_id, product_id, quantity, price, subtotal, status, created_at, name, image = order
        date_str = created_at.strftime("%Y-%m-%d %H:%M")
        
        if date_str not in order_groups:
            order_groups[date_str] = {
                "total": 0,
                "status": status,
                "created_at": created_at,
                "items": []
            }
        
        order_groups[date_str]["total"] += subtotal
        order_groups[date_str]["items"].append({
            "product_id": product_id,
            "name": name,
            "image": image,
            "quantity": quantity,
            "price": price,
            "subtotal": subtotal
        })
    
    cur.close()
    
    return render_template("orders.html", order_groups=order_groups)


# CLEAR CART
@shop_bp.route("/clear_cart", methods=["POST"])
def clear_cart():
    if "user_id" not in session:
        return jsonify({"success": False, "message": "Harus login dulu"})

    user_id = session["user_id"]
    
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM cart WHERE user_id = %s", (user_id,))
    mysql.connection.commit()
    cur.close()
    
    session["cart_total"] = 0
    
    return jsonify({"success": True, "cartCount": 0})


# GET CART COUNT (API)
@shop_bp.route("/api/cart_count")
def get_cart_count():
    if "user_id" not in session:
        return jsonify({"count": 0})
    
    user_id = session["user_id"]
    
    cur = mysql.connection.cursor()
    cur.execute("SELECT SUM(quantity) FROM cart WHERE user_id = %s", (user_id,))
    count = cur.fetchone()[0] or 0
    cur.close()
    
    return jsonify({"count": count})
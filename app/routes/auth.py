from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import mysql

auth_bp = Blueprint("auth", __name__)

# ==================== HELPER FUNCTIONS ====================
def sync_cart_from_session_to_db(user_id):
    """
    Jika ada cart di session (guest cart), pindahkan ke database
    setelah user login/register
    """
    if 'guest_cart' in session and session['guest_cart']:
        guest_cart = session['guest_cart']
        
        cur = mysql.connection.cursor()
        
        # Pindahkan setiap item dari guest cart ke database
        for product_id_str, quantity in guest_cart.items():
            product_id = int(product_id_str)
            
            # Cek apakah produk ada di database
            cur.execute("SELECT product_id FROM products WHERE product_id=%s", (product_id,))
            if not cur.fetchone():
                continue
            
            # Cek apakah item sudah ada di cart user
            cur.execute("""
                SELECT cart_id, quantity FROM cart 
                WHERE user_id=%s AND product_id=%s
            """, (user_id, product_id))
            existing_item = cur.fetchone()
            
            if existing_item:
                # Update quantity
                cart_id, existing_qty = existing_item
                new_quantity = existing_qty + quantity
                cur.execute("""
                    UPDATE cart SET quantity=%s
                    WHERE cart_id=%s
                """, (new_quantity, cart_id))
            else:
                # Insert item baru
                cur.execute("""
                    INSERT INTO cart (user_id, product_id, quantity)
                    VALUES (%s, %s, %s)
                """, (user_id, product_id, quantity))
        
        mysql.connection.commit()
        cur.close()
        
        # Clear guest cart dari session
        session.pop('guest_cart', None)
        return True
    
    return False

def get_cart_count_from_db(user_id):
    """Ambil jumlah item di keranjang dari database (STRUKTUR BARU)"""
    cur = mysql.connection.cursor()
    
    # Query ke tabel cart (bukan carts)
    cur.execute("SELECT SUM(quantity) FROM cart WHERE user_id=%s", (user_id,))
    result = cur.fetchone()
    cur.close()
    
    return result[0] if result and result[0] else 0
# ==================== ROUTES ====================
@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        email = request.form["email"]
        password = request.form["password"]
        
        # Validasi
        if not username or not email or not password:
            flash("Semua field harus diisi!", "danger")
            return render_template("register.html")
        
        # Hapus validasi panjang password
        # Password bisa berapa pun panjangnya (termasuk kosong, tapi sudah dicek di atas)
        
        cur = mysql.connection.cursor()
        
        # Cek apakah username sudah ada
        cur.execute("SELECT user_id FROM users WHERE username=%s", (username,))
        if cur.fetchone():
            flash("Username sudah digunakan!", "danger")
            cur.close()
            return render_template("register.html")
        
        # Cek apakah email sudah ada
        cur.execute("SELECT user_id FROM users WHERE email=%s", (email,))
        if cur.fetchone():
            flash("Email sudah terdaftar!", "danger")
            cur.close()
            return render_template("register.html")
        
        # Hash password dan buat user baru
        hashed_password = generate_password_hash(password)
        
        cur.execute(
            "INSERT INTO users (username, email, password, role) VALUES (%s, %s, %s, 'user')",
            (username, email, hashed_password)
        )
        mysql.connection.commit()
        
        user_id = cur.lastrowid
        cur.close()
        
        # Set session
        session["user_id"] = user_id
        session["username"] = username
        session["role"] = "user"
        
        # Sync guest cart ke database jika ada
        sync_cart_from_session_to_db(user_id)
        
        # Update cart count
        cart_count = get_cart_count_from_db(user_id)
        session["cart_total"] = cart_count
        
        flash("Registrasi berhasil! Selamat datang!", "success")
        return redirect(url_for("shop.index"))

    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password_input = request.form["password"]
        
        if not username or not password_input:
            flash("Username dan password harus diisi!", "danger")
            return render_template("login.html")

        cur = mysql.connection.cursor()
        cur.execute(
            "SELECT user_id, username, password, role FROM users WHERE username=%s OR email=%s",
            (username, username)
        )
        user = cur.fetchone()
        cur.close()

        if user and check_password_hash(user[2], password_input):
            # Set session
            session["user_id"] = user[0]
            session["username"] = user[1]
            session["role"] = user[3]
            
            # Sync guest cart ke database jika ada
            sync_cart_from_session_to_db(user[0])
            
            # Update cart count
            cart_count = get_cart_count_from_db(user[0])
            session["cart_total"] = cart_count
            
            flash("Login berhasil!", "success")
            
            # Redirect ke halaman sebelumnya atau home
            next_page = request.args.get('next')
            return redirect(next_page or url_for("shop.index"))
        
        flash("Username/email atau password salah!", "danger")

    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    # Simpan username untuk flash message
    username = session.get("username", "User")
    
    # Clear semua session
    session.clear()
    
    flash(f"Goodbye, {username}! Anda telah logout.", "info")
    return redirect(url_for("shop.index"))


# ==================== GUEST CART SUPPORT ====================
@auth_bp.route("/api/guest_cart_count")
def guest_cart_count():
    """API untuk mendapatkan jumlah item di guest cart"""
    count = 0
    if 'guest_cart' in session:
        for quantity in session['guest_cart'].values():
            count += quantity
    
    return jsonify({"count": count})


# ==================== PROFILE PAGE ====================
@auth_bp.route("/profile")
def profile():
    if "user_id" not in session:
        flash("Silakan login terlebih dahulu", "warning")
        return redirect(url_for("auth.login"))
    
    user_id = session["user_id"]
    cur = mysql.connection.cursor()
    
    # Ambil data user
    cur.execute("""
        SELECT username, email, created_at, role 
        FROM users 
        WHERE user_id = %s
    """, (user_id,))
    
    user = cur.fetchone()
    
    # Ambil jumlah order
    cur.execute("""
        SELECT COUNT(DISTINCT created_at) as order_count
        FROM `order`
        WHERE user_id = %s AND status = 'paid'
    """, (user_id,))
    
    order_count = cur.fetchone()[0] or 0
    
    # Ambil total belanja
    cur.execute("""
        SELECT SUM(subtotal) as total_spent
        FROM `order`
        WHERE user_id = %s AND status = 'paid'
    """, (user_id,))
    
    total_spent = cur.fetchone()[0] or 0
    
    cur.close()
    
    return render_template(
        "profile.html",
        user={
            "username": user[0],
            "email": user[1],
            "created_at": user[2],
            "role": user[3]
        },
        order_count=order_count,
        total_spent=total_spent
    )


# ==================== CHANGE PASSWORD ====================
@auth_bp.route("/change_password", methods=["GET", "POST"])
def change_password():
    if "user_id" not in session:
        flash("Silakan login terlebih dahulu", "warning")
        return redirect(url_for("auth.login"))
    
    if request.method == "POST":
        current_password = request.form["current_password"]
        new_password = request.form["new_password"]
        confirm_password = request.form["confirm_password"]
        
        if not current_password or not new_password or not confirm_password:
            flash("Semua field harus diisi!", "danger")
            return render_template("change_password.html")
        
        if new_password != confirm_password:
            flash("Password baru tidak cocok!", "danger")
            return render_template("change_password.html")
        
        if len(new_password) < 6:
            flash("Password baru minimal 6 karakter!", "danger")
            return render_template("change_password.html")
        
        user_id = session["user_id"]
        cur = mysql.connection.cursor()
        
        # Verifikasi password saat ini
        cur.execute("SELECT password FROM users WHERE user_id=%s", (user_id,))
        user = cur.fetchone()
        
        if not user or not check_password_hash(user[0], current_password):
            flash("Password saat ini salah!", "danger")
            cur.close()
            return render_template("change_password.html")
        
        # Update password baru
        hashed_new_password = generate_password_hash(new_password)
        cur.execute("""
            UPDATE users SET password=%s 
            WHERE user_id=%s
        """, (hashed_new_password, user_id))
        
        mysql.connection.commit()
        cur.close()
        
        flash("Password berhasil diubah!", "success")
        return redirect(url_for("auth.profile"))
    
    return render_template("change_password.html")
# ==========================
# IMPORT LIBRARY
# ==========================
from flask import Flask, render_template, session, request, redirect, url_for, flash
from flask_mysqldb import MySQL

# ==========================
# INISIALISASI APP
# ==========================
app = Flask(__name__)
app.secret_key = '!@#$%'

# ==========================
# KONFIGURASI DATABASE
# ==========================
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB'] = 'flaskmysql'

# INISIALISASI MYSQL
mysql = MySQL(app)

# ==========================
# ROUTE: HALAMAN UTAMA
# ==========================
@app.route('/')
def home():
    """Halaman utama sebelum login"""
    return render_template('home.html')

@app.route('/')
def index():
    return render_template('index.html')

# ==========================
# ROUTE: LOGIN
# ==========================
@app.route('/login', methods=['GET', 'POST'])
def login():
    """Proses login pengguna"""
    if request.method == 'POST':
        email = request.form['email']
        passwd = request.form['password']

        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users WHERE email = %s AND password = %s", (email, passwd))
        result = cur.fetchone()
        cur.close()

        if result:
            session['is_logged_in'] = True
            session['username'] = result[1]
            flash(f'Login berhasil! Selamat datang, {result[1]}', 'success')
            return redirect(url_for('home'))
        else:
            flash('Email atau password salah!', 'danger')

    return render_template('login.html')

# ==========================
# ROUTE: REGISTER
# ==========================
@app.route('/register', methods=['GET', 'POST'])
def register():
    """Form registrasi akun baru"""
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']

        # Validasi: Pastikan password angka saja
        if not password.isdigit():
            flash("Password harus berupa angka!", "danger")
            return redirect(url_for('register'))

        cur = mysql.connection.cursor()
        # Cek apakah email sudah ada
        cur.execute("SELECT * FROM users WHERE email = %s", (email,))
        existing = cur.fetchone()

        if existing:
            flash("Email sudah terdaftar.", "danger")
        else:
            # Masukkan data baru
            cur.execute(
                "INSERT INTO users (username, email, password) VALUES (%s, %s, %s)",
                (username, email, password)
            )
            mysql.connection.commit()
            flash("Pendaftaran berhasil! Silakan login.", "success")
            return redirect(url_for('login'))

        cur.close()

    return render_template('register.html')

# ==========================
# ROUTE: REKOMENDASI BAND
# ==========================
@app.route('/bands')
def bands():
    """Halaman rekomendasi band"""
    if 'is_logged_in' not in session:
        flash("Silakan login untuk melihat rekomendasi band.", "warning")
        return redirect(url_for('login'))
    return render_template('bands.html')

# ==========================
# ROUTE: LOGOUT
# ==========================
@app.route('/logout')
def logout():
    """Logout pengguna"""
    session.clear()
    flash('Anda telah logout.', 'info')
    return redirect(url_for('home'))

# ==========================
# MAIN
# ==========================
if __name__ == '__main__':
    app.run(debug=True)

# import library
from flask import Flask, render_template, session, request, redirect, url_for, flash
from flask_mysqldb import MySQL

# init main app
app = Flask(__name__)
app.secret_key = '!@#$%'

# konfigurasi database
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB'] = 'flaskmysql'

# inisialisasi koneksi MySQL
mysql = MySQL(app)

# ==========================
# ROUTE: HALAMAN UTAMA
# ==========================
@app.route('/')
def index():
    """Halaman utama - tampilkan index.html"""
    return render_template('index.html')

# ==========================
# ROUTE: LOGIN
# ==========================
@app.route('/login', methods=['GET', 'POST'])
def login():
    """Proses login pengguna"""
    if request.method == 'POST' and 'email' in request.form and 'password' in request.form:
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


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']

        if email in users:
            flash("Email sudah terdaftar.", "error")
        else:
            users[email] = {"username": username, "password": password}
            flash("Pendaftaran berhasil! Silakan login.", "success")
            return redirect(url_for('login'))
    return render_template('register.html')

# ==========================
# ROUTE: HOME (Setelah Login)
# ==========================
@app.route('/home')
def home():
    """Halaman home setelah login"""
    if 'is_logged_in' in session:
        username = session['username']
        cur = mysql.connection.cursor()
        cur.execute("SELECT id, username, email FROM users")
        users = cur.fetchall()
        cur.close()
        return render_template('home.html', username=username, users=users)
    else:
        return redirect(url_for('login'))

# ==========================
# ROUTE: REKOMENDASI BAND
# ==========================
@app.route('/bands')
def bands():
    """Langsung render tanpa data dari Python"""
    return render_template('bands.html')

# ==========================
# ROUTE: LOGOUT
# ==========================
@app.route('/logout')
def logout():
    """Logout pengguna"""
    session.pop('is_logged_in', None)
    session.pop('username', None)
    flash('Anda telah logout.', 'info')
    return redirect(url_for('index'))  # logout kembali ke web awal

# ==========================
# MAIN
# ==========================
if __name__ == '__main__':
    app.run(debug=True)

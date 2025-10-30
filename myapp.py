from flask import Flask, render_template, session, request, redirect, url_for, flash
from flask_mysqldb import MySQL

# INISIALISASI APP
app = Flask(__name__)
# Ganti dengan secret key yang lebih aman di lingkungan produksi
app.secret_key = 'playstation_member_secret_key!@#$%'

# KONFIGURASI DATABASE
# Pastikan Anda telah membuat database 'playstation_db' dan tabel 'users'
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB'] = 'playstation_db' 

# INISIALISASI MYSQL
mysql = MySQL(app)

# ROUTE: HALAMAN UTAMA (Beranda/Landing Page)
@app.route('/')
def home():
    """Halaman utama sebelum login"""
    return render_template('home.html')

# ROUTE: TENTANG KAMI
@app.route('/about')
def about():
    """Halaman tentang kami, Visi & Misi"""
    return render_template('about.html')

# ROUTE: LOGIN
@app.route('/login', methods=['GET', 'POST'])
def login():
    """Proses login pengguna"""
    if request.method == 'POST':
        email = request.form['email']
        passwd = request.form['password']

        cur = mysql.connection.cursor()
        cur.execute("SELECT id, username, email, password FROM users WHERE email = %s AND password = %s", (email, passwd))
        result = cur.fetchone()
        cur.close()

        if result:
            session['is_logged_in'] = True
            session['username'] = result[1]
            flash(f'Login berhasil! Selamat datang, {result[1]}', 'success')
            return redirect(url_for('games'))
        else:
            flash('Email atau password salah!', 'danger')

    return render_template('login.html')

# ROUTE: REGISTER
@app.route('/register', methods = ['GET', 'POST'])
def register():
    """Form registrasi akun baru"""
    if request.method == 'POST':
        username = request.form ['username']
        email = request.form ['email']
        password = request.form ['password']

        # Validasi: Pastikan password angka saja (hanya untuk demo)
        if not password.isdigit():
            flash("Password harus berupa angka (hanya untuk demo)!", "danger")
            return redirect(url_for('register'))

        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users WHERE email = %s", (email,))
        existing = cur.fetchone()

        if existing:
            flash("Email sudah terdaftar.", "danger")
        else:
            cur.execute(
                "INSERT INTO users (username, email, password) VALUES (%s, %s, %s)",
                (username, email, password)
            )
            mysql.connection.commit()
            flash("Pendaftaran berhasil! Silakan login.", "success")
            return redirect(url_for('login'))

        cur.close()

    return render_template('register.html')

# ROUTE: LOGOUT
@app.route('/logout')
def logout():
    """Logout pengguna"""
    session.clear()
    flash('Anda telah logout.', 'info')
    return redirect(url_for('home'))

# ROUTE: DAFTAR GAMES/KONTEN UTAMA MEMBER
@app.route('/games')
def games():
    """Halaman daftar game (memerlukan login)"""
    if not session.get('is_logged_in'):
        flash("Silakan login untuk melihat daftar game eksklusif.", "warning")
        return redirect(url_for('login'))
    
    user = session.get('username', 'Member') 
    return render_template('games.html', username=user)


# Tambahkan kode ini di app.py Anda:
# ROUTE: KELOLA LANGGANAN
@app.route('/manage-subscription')
def manage_subscription():
    """Halaman untuk mengelola status langganan member (memerlukan login)"""
    if not session.get('is_logged_in'):
        flash("Silakan login untuk mengelola langganan Anda.", "warning")
        return redirect(url_for('login'))
        
    return render_template('manage_subscription.html')

# ROUTE: SIMULASI AKSI LANGGANAN (misalnya: Perpanjang/Batalkan)
@app.route('/subscription-action/<action>')
def subscription_action(action):
    """Simulasi pemrosesan aksi langganan"""
    if not session.get('is_logged_in'):
        return redirect(url_for('login'))
    
    if action == 'cancel':
        flash("Langganan Anda telah berhasil dibatalkan. Anda akan kehilangan akses premium setelah periode ini berakhir.", "info")
    elif action == 'renew':
        flash("Terima kasih! Langganan Anda telah berhasil diperpanjang untuk 12 bulan ke depan.", "success")
    else:
        flash("Aksi tidak valid.", "danger")
        
    # Setelah aksi, arahkan kembali ke Beranda atau halaman Kelola Langganan
    return redirect(url_for('home'))
    

# MAIN
if __name__ == '__main__':
    app.run(debug=True)
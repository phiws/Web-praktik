from flask import Flask, render_template, session, request, redirect, url_for, flash
from flask_mysqldb import MySQL
from datetime import date, timedelta

app = Flask(__name__)
app.secret_key = 'playstation_member_secret_key!@#$%'

# ======================
# KONFIGURASI DATABASE
# ======================
app.config.update(
    MYSQL_HOST='localhost',
    MYSQL_USER='root',
    MYSQL_PASSWORD='',
    MYSQL_DB='playstation_db'
)
mysql = MySQL(app)

# Metode pembayaran tersedia
PAYMENT_METHODS = [
    ("gopay", "GoPay"),
    ("Qris", "QRIS"),
    ("dana", "DANA")
]

# ======================
# ROUTE DASAR
# ======================
@app.route('/')
def home():
    return render_template('home.html')


@app.route('/about')
def about():
    return render_template('about.html')

# ======================
# REGISTER (Plain Text Password)
# ======================
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        email = request.form['email'].strip().lower()
        password = request.form['password'] # Password Plain Text

        if not username or not email or not password:
            flash('Lengkapi semua data.', 'warning')
            return render_template('register.html')

        cur = mysql.connection.cursor()
        cur.execute("SELECT id FROM users WHERE email = %s OR username = %s", (email, username))
        existing = cur.fetchone()

        if existing:
            flash('Email atau username sudah digunakan.', 'danger')
            cur.close()
            return render_template('register.html')

        # Simpan password PLAIN TEXT
        cur.execute(
            "INSERT INTO users (username, email, password, is_subscribed) VALUES (%s, %s, %s, 0)",
            (username, email, password)
        )
        mysql.connection.commit()
        cur.close()
        flash('Pendaftaran berhasil! Silakan login.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')


# ======================
# LOGIN 
# ======================
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        passwd = request.form['password']

        cur = mysql.connection.cursor()
        # Ambil data: (0:id, 1:username, 2:email, 3:password_plain, 4:is_subscribed)
        cur.execute("SELECT id, username, email, password, is_subscribed FROM users WHERE email = %s", (email,))
        user = cur.fetchone()
        cur.close()

        if user:
            stored_pass = user[3]
            # Bandingkan password PLAIN TEXT
            if stored_pass == passwd: 
                session.clear()
                session['is_logged_in'] = True
                session['username'] = user[1]
                session['is_subscribed'] = bool(user[4])
                flash(f'Selamat datang kembali, {user[1]}!', 'success')
                return redirect(url_for('home'))
            
        flash('Email atau password salah.', 'danger')

    return render_template('login.html')


# ======================
# LOGOUT
# ======================
@app.route('/logout')
def logout():
    session.clear()
    flash('Anda telah logout.', 'info')
    return redirect(url_for('home'))


# ======================
# HALAMAN GAME
# ======================
@app.route('/games')
def games():
    if not session.get('is_logged_in'):
        flash('Silakan login untuk melihat daftar game.', 'warning')
        return redirect(url_for('login'))

    is_premium = session.get('is_subscribed', False)

    free_games = [
        {"title": "Rocket League", "slug": "rocket-league"},
        {"title": "Astro’s Playroom", "slug": "astros-playroom"},
        {"title": "Fall Guys", "slug": "fall-guys"},
    ]

    premium_games = [
        {"title": "God of War Ragnarök", "slug": "gow-ragnarok"},
        {"title": "Spider-Man 2", "slug": "spider-man-2"},
        {"title": "Final Fantasy XVI", "slug": "ff-xvi"},
    ]

    return render_template('games.html',
                           username=session.get('username'),
                           is_premium=is_premium,
                           free_games=free_games,
                           premium_games=premium_games)


# ======================
# KELOLA LANGGANAN (dashboard.html)
# ======================
@app.route('/manage-subscription')
def manage_subscription():
    if not session.get('is_logged_in'):
        flash('Silakan login untuk mengelola langganan.', 'warning')
        return redirect(url_for('login'))

    cur = mysql.connection.cursor()
    # Ambil data: (0:is_subscribed, 1:subscription_start, 2:subscription_end, 3:payment_method)
    cur.execute("SELECT is_subscribed, subscription_start, subscription_end, payment_method FROM users WHERE username = %s",
                (session['username'],))
    user = cur.fetchone()
    cur.close()

    if not user:
        flash('Data pengguna tidak ditemukan. Silakan login ulang.', 'danger')
        session.clear()
        return redirect(url_for('login'))

    is_subscribed = bool(user[0])
    start = user[1]
    end = user[2]
    payment_method = user[3]

    def fmt(d):
        if not d:
            return None
        try:
            return d.strftime('%Y-%m-%d')
        except:
            return str(d)

    return render_template('pembayaran.html',
                           username=session.get('username'),
                           subscribed=is_subscribed,
                           start=fmt(start),
                           end=fmt(end),
                           payment_method=payment_method,
                           payment_methods=PAYMENT_METHODS)


# ======================
# AKTIFKAN LANGGANAN
# ======================
@app.route('/subscribe', methods=['POST'])
def subscribe():
    if not session.get('is_logged_in'):
        return redirect(url_for('login'))

    selected_method = request.form.get('payment_method')
    if not selected_method:
        flash('Silakan pilih metode pembayaran terlebih dahulu.', 'warning')
        return redirect(url_for('manage_subscription'))

    today = date.today()
    next_month = today + timedelta(days=30)

    cur = mysql.connection.cursor()
    cur.execute("""
        UPDATE users
        SET is_subscribed=1, subscription_start=%s, subscription_end=%s, payment_method=%s
        WHERE username=%s
    """, (today, next_month, selected_method, session['username']))
    mysql.connection.commit()
    cur.close()

    session['is_subscribed'] = True
    flash('Langganan Premium aktif selama 30 hari!', 'success')
    return redirect(url_for('manage_subscription'))


# ======================
# BATALKAN LANGGANAN
# ======================
@app.route('/unsubscribe', methods=['POST'])
def unsubscribe():
    if not session.get('is_logged_in'):
        return redirect(url_for('login'))

    cur = mysql.connection.cursor()
    cur.execute("""
        UPDATE users
        SET is_subscribed=0, subscription_start=NULL, subscription_end=NULL, payment_method=NULL
        WHERE username=%s
    """, (session['username'],))
    mysql.connection.commit()
    cur.close()

    session['is_subscribed'] = False
    flash('Langganan dibatalkan.', 'info')
    return redirect(url_for('manage_subscription'))


# ======================
# UPDATE METODE PEMBAYARAN
# ======================
@app.route('/update-payment', methods=['POST'])
def update_payment():
    if not session.get('is_logged_in'):
        return redirect(url_for('login'))

    new_method = request.form.get('payment_method')
    if not new_method:
        flash('Pilih metode pembayaran.', 'warning')
        return redirect(url_for('manage_subscription'))

    cur = mysql.connection.cursor()
    cur.execute("UPDATE users SET payment_method=%s WHERE username=%s", (new_method, session['username']))
    mysql.connection.commit()
    cur.close()

    flash('Metode pembayaran berhasil diperbarui.', 'success')
    return redirect(url_for('manage_subscription'))


if __name__ == '__main__':
    app.run(debug=True)
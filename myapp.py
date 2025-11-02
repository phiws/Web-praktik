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
# REGISTER
# ======================
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        email = request.form['email'].strip().lower()
        password = request.form['password']

        cur = mysql.connection.cursor()
        cur.execute("SELECT id FROM users WHERE email = %s", (email,))
        existing = cur.fetchone()

        if existing:
            flash('Email sudah digunakan. Silakan gunakan email lain.', 'danger')
            cur.close()
        else:
            # Simpan password langsung tanpa hash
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
        cur.execute("SELECT id, username, email, password, is_subscribed FROM users WHERE email = %s", (email,))
        user = cur.fetchone()
        cur.close()

        if user:
            stored_pass = user[3]
            if stored_pass == passwd:  # langsung cocokkan tanpa hash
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
        {"title": "Rocket League", "type": "Gratis"},
        {"title": "Astro’s Playroom", "type": "Gratis"},
        {"title": "Fall Guys", "type": "Gratis"},
    ]

    premium_games = [
        {"title": "God of War Ragnarök", "type": "Premium"},
        {"title": "Spider-Man 2", "type": "Premium"},
        {"title": "Final Fantasy XVI", "type": "Premium"},
    ]

    return render_template('games.html',
                           username=session['username'],
                           is_premium=is_premium,
                           free_games=free_games,
                           premium_games=premium_games)


# ======================
# KELOLA LANGGANAN
# ======================
@app.route('/manage-subscription')
def manage_subscription():
    if not session.get('is_logged_in'):
        flash('Silakan login untuk mengelola langganan.', 'warning')
        return redirect(url_for('login'))

    cur = mysql.connection.cursor()
    cur.execute("SELECT is_subscribed, subscription_start, subscription_end FROM users WHERE username = %s",
                (session['username'],))
    user = cur.fetchone()
    cur.close()

    if not user:
        flash('Data pengguna tidak ditemukan. Silakan login ulang.', 'danger')
        session.clear()
        return redirect(url_for('login'))

    return render_template('dashboard.html',
                           username=session['username'],
                           subscribed=user[0],
                           start=user[1],
                           end=user[2])


# ======================
# AKTIFKAN LANGGANAN
# ======================
@app.route('/subscribe', methods=['POST'])
def subscribe():
    if not session.get('is_logged_in'):
        return redirect(url_for('login'))

    today = date.today()
    next_month = today + timedelta(days=30)

    cur = mysql.connection.cursor()
    cur.execute("""
        UPDATE users
        SET is_subscribed=1, subscription_start=%s, subscription_end=%s
        WHERE username=%s
    """, (today, next_month, session['username']))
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
        SET is_subscribed=0, subscription_start=NULL, subscription_end=NULL
        WHERE username=%s
    """, (session['username'],))
    mysql.connection.commit()
    cur.close()

    session['is_subscribed'] = False
    flash('Langganan dibatalkan.', 'info')
    return redirect(url_for('manage_subscription'))


if __name__ == '__main__':
    app.run(debug=True)

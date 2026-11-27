from flask import Flask, render_template, request, redirect, session
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = "valavan_secret_key_123"

def init_db():
    conn = sqlite3.connect('bank.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEaER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT,
            balance INTEGER
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            type TEXT,
            amount INTEGER,
            time TEXT
        )
    ''')
    conn.commit()
    conn.close()
   
init_db()

# 1. Register route
@app.route('/register', methods=['GET', 'POST'])
def register():
    error = ""
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        try:
            conn = sqlite3.connect('bank.db')
            cursor = conn.cursor()
            cursor.execute('INSERT INTO users (username, password, balance) VALUES (?,?, 1000)',(username, password))
            conn.commit()
            conn.close()
            return redirect('/login')
        except sqlite3.IntegrityError:
            error = "Username already exists! Enter another username."
    return render_template('register.html', error=error)
# 2.LOGIN ROUTE
@app.route('/login', methods=['GET', 'POST'])
def login():
    error = ""
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
      
        conn = sqlite3.connect('bank.db')
        cursor = conn.cursor()
        cursor.execute('SELECT id FROM users WHERE username = ? AND password = ?', (username, password))
        user = cursor.fetchone()
        conn.close()

        if user:
            session['user_id'] = user[0]
            return redirect('/')
        else:
            error = "Invalid Username or Password!"
    return render_template('login.html', error=error)

# 3.Dashboard
@app.route('/', methods=['GET', 'POST'])
def home():
    if 'user_id' not in session:
        return redirect('/login')

    user_id = session['user_id']
    conn = sqlite3.connect('bank.db')
    cursor = conn.cursor()
    message = ""

    if request.method == 'POST':
        amount = int(request.form['amount'])
        action = request.form['action']
        current_time = datetime.now().strftime("%d-%b-%Y %I:%M %p")

        cursor.execute('SELECT balance FROM users WHERE id = ?', (user_id,))
        current_balance = cursor.fetchone()[0]

        if action == 'deposit' and amount > 0:
            cursor.execute('UPDATE users SET balance = balance + ? WHERE id = ?', (amount, user_id))
            cursor.execute('INSERT INTO transactions (user_id, type, amount, time) VALUES (?, ?, ?, ?)', 
                           (user_id, "Deposited", amount, current_time))
            message = f"Rs. {amount} successfully deposited!"

        elif action == 'withdraw' and amount > 0:
            if amount > current_balance:
                message = "Insufficient Balance!"
            else:
                cursor.execute('UPDATE users SET balance = balance - ? WHERE id = ?', (amount, user_id))
                cursor.execute('INSERT INTO transactions (user_id, type, amount, time) VALUES (?, ?, ?, ?)', 
                               (user_id, "Withdrew", amount, current_time))
                message = f"Rs. {amount} withdrawn!"

        elif action == 'transfer' and amount > 0:
            receiver_name = request.form['receiver'].strip()

            cursor.execute('SELECT username FROM users WHERE id = ?', (user_id,))
            sender_name = cursor.fetchone()[0]

            cursor.execute('SELECT id FROM users WHERE username = ?', (receiver_name,))
            receiver = cursor.fetchone()

            if receiver is None:
                message = f"User '{receiver_name}' not found!"
            elif receiver[0] == user_id:
                message = "Self-transfer not allowed! Enter the another username."
            elif amount > current_balance:
                message = "Insufficient Balance for transfer!"
            else:
                receiver_id = receiver[0]

                cursor.execute('UPDATE users SET balance = balance - ? WHERE id = ?', (amount, user_id))
                cursor.execute('INSERT INTO transactions (user_id, type, amount, time) VALUES(?, ?, ?, ?)',(user_id, f"Sent to {receiver_name}", amount, current_time))

                cursor.execute('UPDATE users SET balance = balance + ? WHERE id = ?', (amount, receiver_id))
                cursor.execute('INSERT INTO transactions (user_id, type, amount, time) VALUES (?, ?, ?, ?)',(receiver_id, f"Received from {sender_name}", amount, current_time))
                message = f"Rs. {amount} successfully sent to {receiver_name}!"

        conn.commit()

    
    cursor.execute('SELECT username, balance FROM users WHERE id = ?', (user_id,))
    user = cursor.fetchone()
    
    if user is None:
        session.clear()
        return redirect('/login')

    cursor.execute('SELECT type, amount, time FROM transactions WHERE user_id = ? ORDER BY id DESC LIMIT 5', (user_id, ))
    history = cursor.fetchall()
    
    conn.close()

    return render_template('index.html', user_name=user[0], balance=user[1], history=history, message=message)
# 4. Logout
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

if __name__ == '__main__':
    app.run(debug=True)

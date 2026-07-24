import pymysql
import re
import json
from flask import Flask, render_template, request, session, redirect, url_for, flash
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = "palki-store-super-secret-key"

DB_HOST = "localhost"
DB_USER = "root"
DB_PASSWORD = ""
DB_NAME = "palki_db"

def get_db_connection():
    return pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        cursorclass=pymysql.cursors.DictCursor
    )

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/search")
def search():
    query = request.args.get("q", "").strip().lower()
    
    products = [
        {"id": 1, "name": "Earring 1", "price": 749, "image": "images/img1c.jpg"},
        {"id": 2, "name": "Earring 2", "price": 749, "image": "images/img2c.jpg"},
        {"id": 3, "name": "Ring", "price": 749, "image": "images/img3c.jpg"}
    ]
    
    results = []
    
    if query:
        for product in products:
            if query in product["name"].lower():
                results.append(product)
                
    return render_template("search.html", query=query, results=results)

@app.route("/cart")
def cart():
    return render_template("cart.html")

@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    if request.method == "POST":
        if not session.get('user_id'):
            flash("Please login to place an order.", "error")
            return redirect(url_for('login'))
        
        full_name = request.form.get('full_name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        address = request.form.get('address')
        city = request.form.get('city')
        pin = request.form.get('pin')
        state = request.form.get('state')
        payment_method = request.form.get('payment_method', 'cod')
        cart_data = request.form.get('cart_data')
        
        items = json.loads(cart_data) if cart_data else []
        total_amount = sum(item['price'] * item['quantity'] for item in items)
        
        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO orders (user_id, full_name, email, phone, address, city, pin, state, payment_method, total_amount) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                (session['user_id'], full_name, email, phone, address, city, pin, state, payment_method, total_amount)
            )
            order_id = cursor.lastrowid
            
            for item in items:
                cursor.execute(
                    "INSERT INTO order_items (order_id, product_name, price, quantity) VALUES (%s, %s, %s, %s)",
                    (order_id, item['name'], item['price'], item['quantity'])
                )
            conn.commit()
        conn.close()
        return render_template("checkout.html", success=True)
        
    return render_template("checkout.html")

@app.route("/contact", methods=["POST"])
def contact():
    name = request.form.get('name')
    email = request.form.get('email')
    message = request.form.get('message')
    
    if name and email and message:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO contact_messages (name, email, message) VALUES (%s, %s, %s)",
                (name, email, message)
            )
            conn.commit()
        conn.close()
        
        flash("Thank you, we will reach you as soon as possible.", "success")
        
    return redirect(request.referrer or url_for('home'))

@app.route("/admin")
def admin():
    conn = get_db_connection()
    with conn.cursor() as cursor:
        cursor.execute("""
            SELECT o.id, o.full_name, o.email, o.phone, o.address, o.city, o.pin, o.state, o.payment_method, o.total_amount, o.status, o.created_at,
                   GROUP_CONCAT(CONCAT(i.product_name, ' (x', i.quantity, ')') SEPARATOR ', ') AS items
            FROM orders o
            LEFT JOIN order_items i ON o.id = i.order_id
            GROUP BY o.id
            ORDER BY o.created_at DESC
        """)
        orders = cursor.fetchall()
        
        cursor.execute("SELECT * FROM contact_messages ORDER BY created_at DESC")
        messages = cursor.fetchall()
        
    conn.close()
    return render_template("admin.html", orders=orders, messages=messages)

@app.route("/admin/order/<int:order_id>/delete", methods=["POST"])
def delete_order(order_id):
    conn = get_db_connection()
    with conn.cursor() as cursor:
        cursor.execute("DELETE FROM orders WHERE id = %s", (order_id,))
        conn.commit()
    conn.close()
    flash("Order deleted.", "success")
    return redirect(url_for('admin'))

@app.route("/admin/message/<int:message_id>/delete", methods=["POST"])
def delete_message(message_id):
    conn = get_db_connection()
    with conn.cursor() as cursor:
        cursor.execute("DELETE FROM contact_messages WHERE id = %s", (message_id,))
        conn.commit()
    conn.close()
    flash("Message deleted.", "success")
    return redirect(url_for('admin'))

@app.route("/wishlist")
def wishlist():
    return render_template("wishlist.html")

@app.route("/blog")
def blog():
    return render_template("blog.html")

@app.route("/bracelets")
def bracelets():
    return render_template("bracelets.html")

@app.route("/jhumkas")
def jhumkas():
    return render_template("jhumkas.html")

@app.route("/necklaces")
def necklaces():
    return render_template("necklaces.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get('username').strip()
        password = request.form.get('password').strip()
        
        if not username or not password:
            flash("Please enter both username and password.", "error")
        else:
            conn = get_db_connection()
            with conn.cursor() as cursor:
                cursor.execute("SELECT id, username, password FROM users WHERE username = %s", (username,))
                user = cursor.fetchone()
            conn.close()

            if user and check_password_hash(user['password'], password):
                session['user_id'] = user['id']
                session['username'] = user['username']
                return redirect(url_for('home'))
            else:
                flash("Invalid username or password.", "error")
                
    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    form_data = {}
    
    if request.method == "POST":
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        
        form_data = {'username': username, 'email': email}

        if not username or not email or not password:
            flash("All fields are required.", "error")
        elif not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            flash("Invalid email address.", "error")
        elif len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
        else:
            conn = get_db_connection()
            with conn.cursor() as cursor:
                cursor.execute("SELECT id FROM users WHERE username = %s OR email = %s", (username, email))
                existing_user = cursor.fetchone()
                
                if existing_user:
                    flash("Username or email already exists.", "error")
                else:
                    hashed = generate_password_hash(password)
                    try:
                        cursor.execute(
                            "INSERT INTO users (username, email, password) VALUES (%s, %s, %s)",
                            (username, email, hashed)
                        )
                        conn.commit()
                        
                        login_url = url_for('login')
                        flash(f"Registration successful! <a href='{login_url}'>Login here</a>", "success")
                        
                        form_data = {}
                        
                    except Exception as e:
                        conn.rollback()
                        flash("Something went wrong. Please try again.", "error")
            conn.close()

    return render_template("register.html", form_data=form_data)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == "__main__":
    app.run(debug=True)
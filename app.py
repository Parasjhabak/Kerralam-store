import os
import pymysql
import re
import json

from flask import (
    Flask,
    render_template,
    request,
    session,
    redirect,
    url_for,
    flash
)

from werkzeug.security import check_password_hash, generate_password_hash


# ============================================================
# FLASK APP
# ============================================================

app = Flask(__name__)

# Use environment variable on Render
app.secret_key = os.environ.get(
    "SECRET_KEY",
    "palki-store-super-secret-key"
)


# ============================================================
# DATABASE CONFIGURATION
# ============================================================

DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_USER = os.environ.get("DB_USER", "root")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
DB_NAME = os.environ.get("DB_NAME", "palki_db")
DB_PORT = int(os.environ.get("DB_PORT", "3306"))


def get_db_connection():

    return pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        port=DB_PORT,
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=10
    )


# ============================================================
# HOME
# ============================================================

@app.route("/")
def home():

    return render_template("index.html")


# ============================================================
# SEARCH
# ============================================================

@app.route("/search")
def search():

    query = request.args.get("q", "").strip().lower()

    products = [
        {
            "id": 1,
            "name": "Earring 1",
            "price": 749,
            "image": "images/img1c.jpg"
        },
        {
            "id": 2,
            "name": "Earring 2",
            "price": 749,
            "image": "images/img2c.jpg"
        },
        {
            "id": 3,
            "name": "Ring",
            "price": 749,
            "image": "images/img3c.jpg"
        }
    ]

    results = []

    if query:

        for product in products:

            if query in product["name"].lower():

                results.append(product)

    return render_template(
        "search.html",
        query=query,
        results=results
    )


# ============================================================
# CART
# ============================================================

@app.route("/cart")
def cart():

    return render_template("cart.html")


# ============================================================
# CHECKOUT
# ============================================================

@app.route("/checkout", methods=["GET", "POST"])
def checkout():

    if request.method == "POST":

        # User must login before ordering
        if not session.get("user_id"):

            flash(
                "Please login to place an order.",
                "error"
            )

            return redirect(url_for("login"))

        full_name = request.form.get("full_name")
        email = request.form.get("email")
        phone = request.form.get("phone")
        address = request.form.get("address")
        city = request.form.get("city")
        pin = request.form.get("pin")
        state = request.form.get("state")

        payment_method = request.form.get(
            "payment_method",
            "cod"
        )

        cart_data = request.form.get("cart_data")

        try:

            items = json.loads(cart_data) if cart_data else []

        except json.JSONDecodeError:

            items = []

        total_amount = sum(
            item["price"] * item["quantity"]
            for item in items
        )

        conn = None

        try:

            conn = get_db_connection()

            with conn.cursor() as cursor:

                # Insert main order
                cursor.execute(
                    """
                    INSERT INTO orders
                    (
                        user_id,
                        full_name,
                        email,
                        phone,
                        address,
                        city,
                        pin,
                        state,
                        payment_method,
                        total_amount
                    )
                    VALUES
                    (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        session["user_id"],
                        full_name,
                        email,
                        phone,
                        address,
                        city,
                        pin,
                        state,
                        payment_method,
                        total_amount
                    )
                )

                order_id = cursor.lastrowid

                # Insert individual products
                for item in items:

                    cursor.execute(
                        """
                        INSERT INTO order_items
                        (
                            order_id,
                            product_name,
                            price,
                            quantity
                        )
                        VALUES (%s, %s, %s, %s)
                        """,
                        (
                            order_id,
                            item["name"],
                            item["price"],
                            item["quantity"]
                        )
                    )

            conn.commit()

            return render_template(
                "checkout.html",
                success=True
            )

        except Exception as e:

            if conn:
                conn.rollback()

            print("CHECKOUT DATABASE ERROR:", e)

            flash(
                "Unable to place your order. Please try again.",
                "error"
            )

        finally:

            if conn:
                conn.close()

    return render_template("checkout.html")


# ============================================================
# CONTACT FORM
# ============================================================

@app.route("/contact", methods=["POST"])
def contact():

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    message = request.form.get("message", "").strip()

    if not name or not email or not message:

        flash(
            "Please fill in all contact fields.",
            "error"
        )

        return redirect(
            request.referrer or url_for("home")
        )

    conn = None

    try:

        conn = get_db_connection()

        with conn.cursor() as cursor:

            cursor.execute(
                """
                INSERT INTO contact_messages
                (name, email, message)
                VALUES (%s, %s, %s)
                """,
                (
                    name,
                    email,
                    message
                )
            )

        conn.commit()

        flash(
            "Thank you, we will reach you as soon as possible.",
            "success"
        )

    except Exception as e:

        if conn:
            conn.rollback()

        print("CONTACT DATABASE ERROR:", e)

        flash(
            "Unable to send your message. Please try again.",
            "error"
        )

    finally:

        if conn:
            conn.close()

    return redirect(
        request.referrer or url_for("home")
    )


# ============================================================
# ADMIN PANEL
# ============================================================

@app.route("/admin")
def admin():

    conn = None

    try:

        conn = get_db_connection()

        with conn.cursor() as cursor:

            # Get all orders
            cursor.execute(
                """
                SELECT
                    o.id,
                    o.full_name,
                    o.email,
                    o.phone,
                    o.address,
                    o.city,
                    o.pin,
                    o.state,
                    o.payment_method,
                    o.total_amount,
                    o.status,
                    o.created_at,

                    GROUP_CONCAT(
                        CONCAT(
                            i.product_name,
                            ' (x',
                            i.quantity,
                            ')'
                        )
                        SEPARATOR ', '
                    ) AS items

                FROM orders o

                LEFT JOIN order_items i
                ON o.id = i.order_id

                GROUP BY o.id

                ORDER BY o.created_at DESC
                """
            )

            orders = cursor.fetchall()

            # Get contact messages
            cursor.execute(
                """
                SELECT *
                FROM contact_messages
                ORDER BY created_at DESC
                """
            )

            messages = cursor.fetchall()

        return render_template(
            "admin.html",
            orders=orders,
            messages=messages
        )

    except Exception as e:

        print("ADMIN DATABASE ERROR:", e)

        flash(
            "Unable to load admin data.",
            "error"
        )

        return redirect(url_for("home"))

    finally:

        if conn:
            conn.close()


# ============================================================
# DELETE ORDER
# ============================================================

@app.route(
    "/admin/order/<int:order_id>/delete",
    methods=["POST"]
)
def delete_order(order_id):

    conn = None

    try:

        conn = get_db_connection()

        with conn.cursor() as cursor:

            # Delete order items first
            cursor.execute(
                """
                DELETE FROM order_items
                WHERE order_id = %s
                """,
                (order_id,)
            )

            # Delete order
            cursor.execute(
                """
                DELETE FROM orders
                WHERE id = %s
                """,
                (order_id,)
            )

        conn.commit()

        flash(
            "Order deleted.",
            "success"
        )

    except Exception as e:

        if conn:
            conn.rollback()

        print("DELETE ORDER ERROR:", e)

        flash(
            "Unable to delete order.",
            "error"
        )

    finally:

        if conn:
            conn.close()

    return redirect(url_for("admin"))


# ============================================================
# DELETE CONTACT MESSAGE
# ============================================================

@app.route(
    "/admin/message/<int:message_id>/delete",
    methods=["POST"]
)
def delete_message(message_id):

    conn = None

    try:

        conn = get_db_connection()

        with conn.cursor() as cursor:

            cursor.execute(
                """
                DELETE FROM contact_messages
                WHERE id = %s
                """,
                (message_id,)
            )

        conn.commit()

        flash(
            "Message deleted.",
            "success"
        )

    except Exception as e:

        if conn:
            conn.rollback()

        print("DELETE MESSAGE ERROR:", e)

        flash(
            "Unable to delete message.",
            "error"
        )

    finally:

        if conn:
            conn.close()

    return redirect(url_for("admin"))


# ============================================================
# WISHLIST
# ============================================================

@app.route("/wishlist")
def wishlist():

    return render_template("wishlist.html")


# ============================================================
# BLOG
# ============================================================

@app.route("/blog")
def blog():

    return render_template("blog.html")


# ============================================================
# PRODUCT PAGES
# ============================================================

@app.route("/bracelets")
def bracelets():

    return render_template("bracelets.html")


@app.route("/jhumkas")
def jhumkas():

    return render_template("jhumkas.html")


@app.route("/necklaces")
def necklaces():

    return render_template("necklaces.html")


# ============================================================
# LOGIN
# ============================================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form.get(
            "username",
            ""
        ).strip()

        password = request.form.get(
            "password",
            ""
        ).strip()

        if not username or not password:

            flash(
                "Please enter both username and password.",
                "error"
            )

        else:

            conn = None

            try:

                conn = get_db_connection()

                with conn.cursor() as cursor:

                    cursor.execute(
                        """
                        SELECT
                            id,
                            username,
                            password
                        FROM users
                        WHERE username = %s
                        """,
                        (username,)
                    )

                    user = cursor.fetchone()

                if user and check_password_hash(
                    user["password"],
                    password
                ):

                    session["user_id"] = user["id"]
                    session["username"] = user["username"]

                    return redirect(url_for("home"))

                else:

                    flash(
                        "Invalid username or password.",
                        "error"
                    )

            except Exception as e:

                print("LOGIN DATABASE ERROR:", e)

                flash(
                    "Unable to login right now.",
                    "error"
                )

            finally:

                if conn:
                    conn.close()

    return render_template("login.html")


# ============================================================
# REGISTER
# ============================================================

@app.route("/register", methods=["GET", "POST"])
def register():

    form_data = {}

    if request.method == "POST":

        username = request.form.get(
            "username",
            ""
        ).strip()

        email = request.form.get(
            "email",
            ""
        ).strip()

        password = request.form.get(
            "password",
            ""
        )

        form_data = {
            "username": username,
            "email": email
        }

        # Validation
        if not username or not email or not password:

            flash(
                "All fields are required.",
                "error"
            )

        elif not re.match(
            r"[^@]+@[^@]+\.[^@]+",
            email
        ):

            flash(
                "Invalid email address.",
                "error"
            )

        elif len(password) < 6:

            flash(
                "Password must be at least 6 characters.",
                "error"
            )

        else:

            conn = None

            try:

                conn = get_db_connection()

                with conn.cursor() as cursor:

                    # Check existing account
                    cursor.execute(
                        """
                        SELECT id
                        FROM users
                        WHERE username = %s
                        OR email = %s
                        """,
                        (
                            username,
                            email
                        )
                    )

                    existing_user = cursor.fetchone()

                    if existing_user:

                        flash(
                            "Username or email already exists.",
                            "error"
                        )

                    else:

                        hashed_password = generate_password_hash(
                            password
                        )

                        cursor.execute(
                            """
                            INSERT INTO users
                            (
                                username,
                                email,
                                password
                            )
                            VALUES (%s, %s, %s)
                            """,
                            (
                                username,
                                email,
                                hashed_password
                            )
                        )

                        conn.commit()

                        login_url = url_for("login")

                        flash(
                            f"Registration successful! "
                            f"<a href='{login_url}'>Login here</a>",
                            "success"
                        )

                        form_data = {}

            except Exception as e:

                if conn:
                    conn.rollback()

                print("REGISTER DATABASE ERROR:", e)

                flash(
                    "Something went wrong. Please try again.",
                    "error"
                )

            finally:

                if conn:
                    conn.close()

    return render_template(
        "register.html",
        form_data=form_data
    )


# ============================================================
# LOGOUT
# ============================================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# ============================================================
# RUN APPLICATION
# ============================================================

if __name__ == "__main__":

    port = int(
        os.environ.get(
            "PORT",
            5000
        )
    )

    app.run(
        host="0.0.0.0",
        port=port,
        debug=False
    )
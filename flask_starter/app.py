import hashlib
import io
import json
import os
import re
import secrets
import time
import urllib.parse
import urllib.request
import uuid
from datetime import datetime
from functools import wraps

import mysql.connector
from dotenv import load_dotenv
from flask import (
    Flask,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from PIL import Image, ImageOps
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

IS_VERCEL = bool(os.getenv("VERCEL") or os.getenv("VERCEL_ENV"))
IS_PRODUCTION = IS_VERCEL or os.getenv("FLASK_ENV") == "production"

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static"),
    static_url_path="/static",
)

app.secret_key = os.getenv("SECRET_KEY", "lfmis_dev_secret_key_2026")
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024  # 8 MB max upload
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
if IS_PRODUCTION:
    app.config["SESSION_COOKIE_SECURE"] = True

UPLOAD_FOLDER = os.path.join(app.static_folder, "uploads", "products")
try:
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
except OSError:
    # Vercel serverless filesystem is read-only; local disk uploads are skipped in serverless mode.
    pass

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

PARENT_GROUP_IMAGES = {
    "Grains & Cereals": "images/categories/grains.png",
    "Fresh Vegetables": "images/categories/vegetables.png",
    "Fresh Fruits": "images/categories/fruits.png",
    "Flowers & Garlands": "images/categories/flowers.png",
    "Dry Fruits & Nuts": "images/categories/dry-fruits.png",
    "Spices & Condiments": "images/categories/spices.png",
    "Pulses & Legumes": "images/categories/pulses.png",
    "Farm Dairy, Honey & Jaggery": "images/categories/dairy-honey.png",
    "Seeds, Saplings & Organic Inputs": "images/categories/seeds-saplings.png",
}

LOCAL_VILLAGES = [
    "Haliyal",
    "Dandeli",
    "Yellapur",
    "Alnavar",
    "Dharwad",
    "Mundgod",
    "Joida",
    "Hubballi",
    "Karwar",
    "Sirsi",
]


def _resolve_ssl_ca_path():
    ssl_ca = os.getenv("DB_SSL_CA", "").strip()
    if not ssl_ca:
        return None
    if os.path.isfile(ssl_ca):
        return ssl_ca
    if "BEGIN CERTIFICATE" in ssl_ca:
        ca_tmp_path = "/tmp/lfmis_db_ca.pem"
        if not os.path.exists(ca_tmp_path):
            with open(ca_tmp_path, "w", encoding="utf-8") as fh:
                fh.write(ssl_ca.replace("\\n", "\n"))
        return ca_tmp_path
    return None


def get_db():
    db_url = os.getenv("DATABASE_URL") or os.getenv("MYSQL_URL")
    if db_url:
        parsed = urllib.parse.urlparse(db_url)
        host = parsed.hostname
        port = parsed.port or 3306
        user = urllib.parse.unquote(parsed.username or "")
        password = urllib.parse.unquote(parsed.password or "")
        database = parsed.path.lstrip("/")
    else:
        host = os.getenv("DB_HOST", "").strip()
        if not host:
            if IS_PRODUCTION:
                raise RuntimeError(
                    "Database configuration is missing. Set DB_HOST or DATABASE_URL in environment variables."
                )
            host = "localhost"
        port = int(os.getenv("DB_PORT", 3306))
        user = os.getenv("DB_USER", "root")
        password = os.getenv("DB_PASSWORD", "")
        database = os.getenv("DB_NAME", "local_farmer_market")

    connect_kwargs = {
        "host": host,
        "port": port,
        "user": user,
        "password": password,
        "database": database,
        "connection_timeout": 10,
    }

    ssl_ca = _resolve_ssl_ca_path()
    if ssl_ca:
        connect_kwargs["ssl_ca"] = ssl_ca
    elif os.getenv("DB_SSL_DISABLED", "").lower() in ("true", "1", "yes"):
        connect_kwargs["ssl_disabled"] = True

    return mysql.connector.connect(**connect_kwargs)


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def _upload_to_cloudinary(jpeg_bytes: bytes) -> str | None:
    cloudinary_url = os.getenv("CLOUDINARY_URL", "").strip()
    cloud_name = os.getenv("CLOUDINARY_CLOUD_NAME", "").strip()
    api_key = os.getenv("CLOUDINARY_API_KEY", "").strip()
    api_secret = os.getenv("CLOUDINARY_API_SECRET", "").strip()

    if cloudinary_url and not (cloud_name and api_key and api_secret):
        parsed = urllib.parse.urlparse(cloudinary_url)
        cloud_name = parsed.hostname or ""
        api_key = urllib.parse.unquote(parsed.username or "")
        api_secret = urllib.parse.unquote(parsed.password or "")

    if not (cloud_name and api_key and api_secret):
        return None

    timestamp = str(int(time.time()))
    folder = "lfmis/products"
    params_to_sign = f"folder={folder}&timestamp={timestamp}{api_secret}"
    signature = hashlib.sha1(params_to_sign.encode("utf-8")).hexdigest()

    boundary = f"----LFMISBoundary{uuid.uuid4().hex}"
    fields = {
        "api_key": api_key,
        "timestamp": timestamp,
        "folder": folder,
        "signature": signature,
    }

    body = bytearray()
    for key, val in fields.items():
        body.extend(f"--{boundary}\r\n".encode("utf-8"))
        body.extend(f'Content-Disposition: form-data; name="{key}"\r\n\r\n{val}\r\n'.encode("utf-8"))

    body.extend(f"--{boundary}\r\n".encode("utf-8"))
    body.extend(
        f'Content-Disposition: form-data; name="file"; filename="{uuid.uuid4().hex}.jpg"\r\n'.encode("utf-8")
    )
    body.extend(b"Content-Type: image/jpeg\r\n\r\n")
    body.extend(jpeg_bytes)
    body.extend(f"\r\n--{boundary}--\r\n".encode("utf-8"))

    endpoint = f"https://api.cloudinary.com/v1_1/{cloud_name}/image/upload"
    req = urllib.request.Request(
        endpoint,
        data=bytes(body),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
        return payload.get("secure_url")


def save_and_optimize_image(file_storage, fallback_url: str = "") -> tuple[str, str | None]:
    """Optimize uploaded image with Pillow and persist to Cloudinary or local disk.

    Returns (image_path_or_url, optional_warning_message).
    """
    if not file_storage or file_storage.filename == "":
        if fallback_url and re.match(r"^https?://", fallback_url):
            return fallback_url, None
        return "images/placeholder-produce.png", None

    if not allowed_file(file_storage.filename):
        raise ValueError("Unsupported image format. Please upload JPG, PNG, or WEBP.")

    try:
        img = Image.open(file_storage.stream)
        img = ImageOps.exif_transpose(img)
        img = img.convert("RGB")
    except Exception as exc:
        raise ValueError("Invalid or corrupted image file.") from exc

    max_width = 1000
    if img.width > max_width:
        ratio = max_width / float(img.width)
        new_height = int(float(img.height) * ratio)
        img = img.resize((max_width, new_height), Image.Resampling.LANCZOS)

    buffer = io.BytesIO()
    img.save(buffer, format="JPEG", quality=82, optimize=True)
    jpeg_bytes = buffer.getvalue()

    # Prefer Cloudinary in production when configured
    try:
        cloud_url = _upload_to_cloudinary(jpeg_bytes)
        if cloud_url:
            return cloud_url, None
    except Exception:
        # Fall back to local disk or placeholder if Cloudinary upload fails
        pass

    unique_name = f"{uuid.uuid4().hex}.jpg"
    save_path = os.path.join(UPLOAD_FOLDER, unique_name)
    try:
        os.makedirs(UPLOAD_FOLDER, exist_ok=True)
        with open(save_path, "wb") as out_file:
            out_file.write(jpeg_bytes)
        return f"uploads/products/{unique_name}", None
    except OSError:
        if fallback_url and re.match(r"^https?://", fallback_url):
            return fallback_url, None
        return (
            "images/placeholder-produce.png",
            "Serverless storage is read-only without Cloudinary configured; using default produce image.",
        )


def get_csrf_token() -> str:
    if "_csrf_token" not in session:
        session["_csrf_token"] = secrets.token_hex(32)
    return session["_csrf_token"]


@app.before_request
def csrf_protect():
    if request.method == "POST":
        token = session.get("_csrf_token")
        form_token = request.form.get("csrf_token") or request.headers.get("X-CSRFToken")
        if not token or not form_token or not secrets.compare_digest(token, form_token):
            abort(400, description="Invalid or missing CSRF token. Please refresh the page and try again.")


@app.context_processor
def inject_template_globals():
    def product_image_url(image_path: str | None) -> str:
        if image_path and (image_path.startswith("http://") or image_path.startswith("https://")):
            return image_path
        return url_for("static", filename=image_path or "images/placeholder-produce.png")

    return {
        "csrf_token": get_csrf_token,
        "product_image_url": product_image_url,
        "parent_group_images": PARENT_GROUP_IMAGES,
        "local_villages": LOCAL_VILLAGES,
        "current_year": datetime.now().year,
    }


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)

    return decorated


def role_required(*roles):
    def wrapper(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if "user_id" not in session:
                flash("Please log in first.", "warning")
                return redirect(url_for("login"))
            if session.get("role") not in roles:
                flash("You do not have permission to access that page.", "danger")
                return redirect(url_for("home"))
            return f(*args, **kwargs)

        return decorated

    return wrapper


@app.route("/api/health")
def health_check():
    conn = None
    cur = None
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT 1")
        cur.fetchone()
        return jsonify({"status": "ok", "database": "connected"}), 200
    except Exception as exc:
        return jsonify({"status": "error", "database": "disconnected", "detail": str(exc)}), 503
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


@app.route("/api/products")
def api_products():
    conn = None
    cur = None
    try:
        conn = get_db()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT p.id, p.product_name, p.price, p.unit, p.quantity, p.village, p.status,
                   p.image_path, c.name AS category_name, c.parent_group, u.full_name AS farmer_name
            FROM products p
            JOIN categories c ON p.category_id = c.id
            JOIN users u ON p.farmer_id = u.id
            WHERE p.status = 'available' AND p.quantity > 0
            ORDER BY p.created_at DESC
            LIMIT 50
        """)
        rows = cur.fetchall()
        for row in rows:
            row["price"] = float(row["price"])
            row["quantity"] = float(row["quantity"])
        return jsonify({"products": rows}), 200
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


@app.route("/")
def home():
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT p.*, c.name AS category_name, c.parent_group, u.full_name AS farmer_name
            FROM products p
            JOIN categories c ON p.category_id = c.id
            JOIN users u ON p.farmer_id = u.id
            WHERE p.status = 'available' AND p.quantity > 0
            ORDER BY p.created_at DESC LIMIT 8
        """)
        featured_products = cur.fetchall()

        cur.execute("SELECT * FROM market_prices ORDER BY price_date DESC, id DESC LIMIT 6")
        latest_prices = cur.fetchall()
    finally:
        cur.close()
        conn.close()
    return render_template("home.html", featured_products=featured_products, latest_prices=latest_prices)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "customer")
        village = request.form.get("village", "").strip()
        district = request.form.get("district", "Uttara Kannada").strip() or "Uttara Kannada"
        upi_id = request.form.get("upi_id", "").strip() or None

        if not full_name or not village or len(password) < 6:
            flash("Please fill all required fields (password minimum 6 characters).", "danger")
            return render_template("register.html")
        if not re.match(r"^[6-9]\d{9}$", phone):
            flash("Enter a valid 10-digit Indian mobile number.", "danger")
            return render_template("register.html")
        if role not in ("farmer", "customer"):
            role = "customer"

        conn = get_db()
        cur = conn.cursor(dictionary=True)
        try:
            cur.execute("SELECT id FROM users WHERE phone = %s", (phone,))
            if cur.fetchone():
                flash("This mobile number is already registered. Please log in.", "warning")
                return redirect(url_for("login"))

            pw_hash = generate_password_hash(password)
            cur.execute("""
                INSERT INTO users (full_name, phone, password_hash, role, village, district, upi_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (full_name, phone, pw_hash, role, village, district, upi_id))
            conn.commit()
        finally:
            cur.close()
            conn.close()

        flash("Registration successful! Please log in with your mobile number.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")

        conn = get_db()
        cur = conn.cursor(dictionary=True)
        try:
            cur.execute("SELECT * FROM users WHERE phone = %s", (phone,))
            user = cur.fetchone()
        finally:
            cur.close()
            conn.close()

        if user and check_password_hash(user["password_hash"], password):
            if not user.get("is_verified", 1):
                flash("Your account is currently suspended. Please contact the Haliyal APMC admin.", "danger")
                return render_template("login.html")

            session["user_id"] = user["id"]
            session["full_name"] = user["full_name"]
            session["role"] = user["role"]
            session["village"] = user["village"]
            session["phone"] = user["phone"]
            session["language_pref"] = user.get("language_pref", "en")
            flash(f"Welcome back, {user['full_name']}!", "success")
            if user["role"] == "farmer":
                return redirect(url_for("farmer_dashboard"))
            if user["role"] == "admin":
                return redirect(url_for("admin_panel"))
            return redirect(url_for("buy_products"))

        flash("Invalid mobile number or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out safely.", "info")
    return redirect(url_for("home"))


@app.route("/buy")
def buy_products():
    q = request.args.get("q", "").strip()
    category_id = request.args.get("category_id", "").strip()
    parent_group = request.args.get("group", "").strip()
    village = request.args.get("village", "").strip()
    min_price = request.args.get("min_price", "").strip()
    max_price = request.args.get("max_price", "").strip()
    in_stock = request.args.get("in_stock", "1").strip()

    conn = get_db()
    cur = conn.cursor(dictionary=True)
    try:
        query = """
            SELECT p.*, c.name AS category_name, c.parent_group, u.full_name AS farmer_name
            FROM products p
            JOIN categories c ON p.category_id = c.id
            JOIN users u ON p.farmer_id = u.id
            WHERE 1=1
        """
        params = []

        if in_stock != "0":
            query += " AND p.status = 'available' AND p.quantity > 0"
        if q:
            query += " AND (p.product_name LIKE %s OR p.description LIKE %s OR u.full_name LIKE %s)"
            like_q = f"%{q}%"
            params.extend([like_q, like_q, like_q])
        if category_id.isdigit():
            query += " AND p.category_id = %s"
            params.append(int(category_id))
        if parent_group:
            query += " AND c.parent_group = %s"
            params.append(parent_group)
        if village:
            query += " AND p.village = %s"
            params.append(village)
        if min_price:
            try:
                query += " AND p.price >= %s"
                params.append(float(min_price))
            except ValueError:
                pass
        if max_price:
            try:
                query += " AND p.price <= %s"
                params.append(float(max_price))
            except ValueError:
                pass

        query += " ORDER BY p.created_at DESC"
        cur.execute(query, tuple(params))
        products = cur.fetchall()

        cur.execute("SELECT * FROM categories ORDER BY parent_group, name")
        categories = cur.fetchall()

        cur.execute("SELECT DISTINCT village FROM products ORDER BY village")
        villages = [row["village"] for row in cur.fetchall()]
    finally:
        cur.close()
        conn.close()

    return render_template(
        "buy.html",
        products=products,
        categories=categories,
        villages=villages,
        filters={
            "q": q,
            "category_id": category_id,
            "group": parent_group,
            "village": village,
            "min_price": min_price,
            "max_price": max_price,
            "in_stock": in_stock,
        },
    )


@app.route("/sell", methods=["GET", "POST"])
@role_required("farmer")
def sell_product():
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    try:
        if request.method == "POST":
            product_name = request.form.get("product_name", "").strip()
            category_id = request.form.get("category_id", "").strip()
            price = request.form.get("price", "").strip()
            unit = request.form.get("unit", "kg").strip()
            quantity = request.form.get("quantity", "").strip()
            village = request.form.get("village", session.get("village", "")).strip()
            description = request.form.get("description", "").strip()
            contact_number = request.form.get("contact_number", session.get("phone", "")).strip()
            image_url = request.form.get("image_url", "").strip()

            try:
                price_val = float(price)
                qty_val = float(quantity)
                if not product_name or not category_id.isdigit() or price_val <= 0 or qty_val <= 0:
                    raise ValueError("Please enter valid product name, category, price, and quantity.")
                if not village:
                    raise ValueError("Please enter your village or town name.")
                if not re.match(r"^[6-9]\d{9}$", contact_number):
                    raise ValueError("Please enter a valid 10-digit contact number.")

                uploaded_file = request.files.get("camera_image")
                if not uploaded_file or uploaded_file.filename == "":
                    uploaded_file = request.files.get("gallery_image")

                image_path, warning_msg = save_and_optimize_image(uploaded_file, fallback_url=image_url)

                cur.execute("""
                    INSERT INTO products
                    (farmer_id, category_id, product_name, price, unit, quantity, village, description, contact_number, image_path)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    session["user_id"], int(category_id), product_name, price_val,
                    unit, qty_val, village, description, contact_number, image_path,
                ))
                conn.commit()
                if warning_msg:
                    flash(warning_msg, "warning")
                flash("Produce listed successfully! Customers can now view and contact you.", "success")
                return redirect(url_for("farmer_dashboard"))
            except ValueError as err:
                flash(str(err), "danger")

        cur.execute("SELECT * FROM categories ORDER BY parent_group, name")
        categories = cur.fetchall()
    finally:
        cur.close()
        conn.close()
    return render_template("sell.html", categories=categories)


@app.route("/farmer/dashboard")
@role_required("farmer")
def farmer_dashboard():
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT p.*, c.name AS category_name
            FROM products p
            JOIN categories c ON p.category_id = c.id
            WHERE p.farmer_id = %s
            ORDER BY p.created_at DESC
        """, (session["user_id"],))
        my_products = cur.fetchall()

        cur.execute("""
            SELECT o.*, p.product_name, p.unit, u.full_name AS customer_name, u.phone AS customer_phone
            FROM orders o
            JOIN products p ON o.product_id = p.id
            JOIN users u ON o.customer_id = u.id
            WHERE o.farmer_id = %s
            ORDER BY o.created_at DESC
        """, (session["user_id"],))
        incoming_orders = cur.fetchall()
    finally:
        cur.close()
        conn.close()

    active_listings = sum(1 for p in my_products if p["status"] == "available" and float(p["quantity"]) > 0)
    total_stock = sum(float(p["quantity"]) for p in my_products)
    estimated_value = sum(float(p["price"]) * float(p["quantity"]) for p in my_products)

    kpis = {
        "active_listings": active_listings,
        "total_listings": len(my_products),
        "total_stock": round(total_stock, 2),
        "total_orders": len(incoming_orders),
        "estimated_value": round(estimated_value, 2),
    }
    return render_template("farmer_dashboard.html", products=my_products, orders=incoming_orders, kpis=kpis)


@app.route("/farmer/product/edit/<int:product_id>", methods=["POST"])
@role_required("farmer")
def edit_product(product_id):
    product_name = request.form.get("product_name", "").strip()
    unit = request.form.get("unit", "").strip()
    village = request.form.get("village", "").strip()
    description = request.form.get("description", "").strip()
    requested_status = request.form.get("status", "").strip()

    try:
        price = float(request.form.get("price", 0))
        quantity = float(request.form.get("quantity", 0))
        if price <= 0 or quantity < 0:
            raise ValueError("Price must be greater than 0 and quantity cannot be negative.")
    except ValueError as err:
        flash(str(err), "danger")
        return redirect(url_for("farmer_dashboard"))

    status = requested_status if requested_status in ("available", "out_of_stock") else (
        "available" if quantity > 0 else "out_of_stock"
    )
    if quantity == 0:
        status = "out_of_stock"

    conn = get_db()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            "SELECT * FROM products WHERE id = %s AND farmer_id = %s",
            (product_id, session["user_id"]),
        )
        existing = cur.fetchone()
        if not existing:
            flash("Product not found.", "danger")
            return redirect(url_for("farmer_dashboard"))

        image_path = existing["image_path"]
        uploaded_file = request.files.get("product_image")
        if uploaded_file and uploaded_file.filename:
            try:
                new_img_path, warn = save_and_optimize_image(uploaded_file)
                if warn:
                    flash(warn, "warning")
                else:
                    if image_path.startswith("uploads/"):
                        old_full = os.path.join(app.static_folder, image_path)
                        if os.path.exists(old_full):
                            os.remove(old_full)
                    image_path = new_img_path
            except ValueError as err:
                flash(str(err), "danger")
                return redirect(url_for("farmer_dashboard"))

        cur.execute("""
            UPDATE products
            SET product_name = %s, price = %s, unit = %s, quantity = %s,
                village = %s, description = %s, status = %s, image_path = %s
            WHERE id = %s AND farmer_id = %s
        """, (
            product_name or existing["product_name"],
            price,
            unit or existing["unit"],
            quantity,
            village or existing["village"],
            description,
            status,
            image_path,
            product_id,
            session["user_id"],
        ))
        conn.commit()
    finally:
        cur.close()
        conn.close()

    flash("Product updated successfully.", "success")
    return redirect(url_for("farmer_dashboard"))


@app.route("/farmer/product/delete/<int:product_id>", methods=["POST"])
@role_required("farmer")
def delete_product(product_id):
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("SELECT image_path FROM products WHERE id = %s AND farmer_id = %s", (product_id, session["user_id"]))
        row = cur.fetchone()
        if row:
            if row["image_path"].startswith("uploads/"):
                full_img = os.path.join(app.static_folder, row["image_path"])
                if os.path.exists(full_img):
                    os.remove(full_img)
            cur.execute("DELETE FROM products WHERE id = %s AND farmer_id = %s", (product_id, session["user_id"]))
            conn.commit()
            flash("Product listing deleted.", "info")
    finally:
        cur.close()
        conn.close()
    return redirect(url_for("farmer_dashboard"))


@app.route("/farmer/order/status/<int:order_id>", methods=["POST"])
@role_required("farmer")
def update_order_status(order_id):
    new_status = request.form.get("order_status", "").strip()
    if new_status not in ("pending", "confirmed", "completed", "cancelled"):
        flash("Invalid order status.", "danger")
        return redirect(url_for("farmer_dashboard"))

    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute(
            "UPDATE orders SET order_status = %s WHERE id = %s AND farmer_id = %s",
            (new_status, order_id, session["user_id"]),
        )
        conn.commit()
    finally:
        cur.close()
        conn.close()

    flash(f"Order status updated to {new_status.title()}.", "success")
    return redirect(url_for("farmer_dashboard"))


@app.route("/order/demo-pay/<int:product_id>", methods=["POST"])
@login_required
def demo_pay_order(product_id):
    try:
        qty_ordered = float(request.form.get("quantity_ordered", 0))
    except ValueError:
        qty_ordered = 0

    delivery_mode = request.form.get("delivery_mode", "farm_pickup")
    if delivery_mode not in ("farm_pickup", "local_delivery"):
        delivery_mode = "farm_pickup"

    payment_method = request.form.get("payment_method", "upi_demo")
    if payment_method not in ("upi_demo", "cash_on_pickup", "card_demo"):
        payment_method = "upi_demo"

    payment_status = "pending_pickup" if payment_method == "cash_on_pickup" else "paid_demo"

    conn = get_db()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("SELECT * FROM products WHERE id = %s FOR UPDATE", (product_id,))
        product = cur.fetchone()

        if not product or qty_ordered <= 0 or qty_ordered > float(product["quantity"]):
            conn.rollback()
            flash("Requested quantity is invalid or exceeds available harvest stock.", "danger")
            return redirect(url_for("buy_products"))

        total_amount = round(qty_ordered * float(product["price"]), 2)
        receipt_code = f"LFMIS-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        new_qty = float(product["quantity"]) - qty_ordered
        new_status = "available" if new_qty > 0 else "out_of_stock"

        cur.execute("UPDATE products SET quantity = %s, status = %s WHERE id = %s", (new_qty, new_status, product_id))
        cur.execute("""
            INSERT INTO orders
            (receipt_code, product_id, customer_id, farmer_id, quantity_ordered, total_amount, delivery_mode, payment_method, payment_status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            receipt_code, product_id, session["user_id"], product["farmer_id"],
            qty_ordered, total_amount, delivery_mode, payment_method, payment_status,
        ))
        conn.commit()
    finally:
        cur.close()
        conn.close()

    flash(f"Reservation Confirmed! Demo Receipt ID: {receipt_code} (₹{total_amount:.2f})", "success")
    return redirect(url_for("my_orders"))


@app.route("/orders")
@login_required
def my_orders():
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT o.*, p.product_name, p.unit, p.village, u.full_name AS farmer_name, u.phone AS farmer_phone
            FROM orders o
            JOIN products p ON o.product_id = p.id
            JOIN users u ON o.farmer_id = u.id
            WHERE o.customer_id = %s
            ORDER BY o.created_at DESC
        """, (session["user_id"],))
        orders = cur.fetchall()
    finally:
        cur.close()
        conn.close()
    return render_template("orders.html", orders=orders)


@app.route("/market-prices")
def market_prices():
    category_group = request.args.get("category_group", "").strip()
    market_name = request.args.get("market_name", "").strip()

    conn = get_db()
    cur = conn.cursor(dictionary=True)
    try:
        query = "SELECT * FROM market_prices WHERE 1=1"
        params = []
        if category_group:
            query += " AND category_group = %s"
            params.append(category_group)
        if market_name:
            query += " AND market_name = %s"
            params.append(market_name)
        query += " ORDER BY price_date DESC, market_name ASC"
        cur.execute(query, tuple(params))
        prices = cur.fetchall()

        cur.execute("SELECT DISTINCT category_group FROM market_prices ORDER BY category_group")
        groups = [r["category_group"] for r in cur.fetchall()]
        cur.execute("SELECT DISTINCT market_name FROM market_prices ORDER BY market_name")
        markets = [r["market_name"] for r in cur.fetchall()]
    finally:
        cur.close()
        conn.close()
    return render_template(
        "market_prices.html",
        prices=prices,
        groups=groups,
        markets=markets,
        filters={"category_group": category_group, "market_name": market_name},
    )


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    try:
        if request.method == "POST":
            action = request.form.get("action", "update_profile")
            if action == "change_password":
                current_pw = request.form.get("current_password", "")
                new_pw = request.form.get("new_password", "")
                confirm_pw = request.form.get("confirm_password", "")

                cur.execute("SELECT password_hash FROM users WHERE id = %s", (session["user_id"],))
                row = cur.fetchone()
                if not row or not check_password_hash(row["password_hash"], current_pw):
                    flash("Current password is incorrect.", "danger")
                elif len(new_pw) < 6 or new_pw != confirm_pw:
                    flash("New passwords must match and be at least 6 characters.", "danger")
                else:
                    cur.execute(
                        "UPDATE users SET password_hash = %s WHERE id = %s",
                        (generate_password_hash(new_pw), session["user_id"]),
                    )
                    conn.commit()
                    flash("Password changed successfully.", "success")
            else:
                full_name = request.form.get("full_name", "").strip()
                village = request.form.get("village", "").strip()
                district = request.form.get("district", "Uttara Kannada").strip() or "Uttara Kannada"
                upi_id = request.form.get("upi_id", "").strip() or None
                language_pref = request.form.get("language_pref", "en")
                if language_pref not in ("en", "kn"):
                    language_pref = "en"

                if not full_name or not village:
                    flash("Name and village cannot be empty.", "danger")
                else:
                    cur.execute(
                        "UPDATE users SET full_name = %s, village = %s, district = %s, upi_id = %s, language_pref = %s WHERE id = %s",
                        (full_name, village, district, upi_id, language_pref, session["user_id"]),
                    )
                    conn.commit()
                    session["full_name"] = full_name
                    session["village"] = village
                    session["language_pref"] = language_pref
                    flash("Account settings updated.", "success")

        cur.execute("SELECT * FROM users WHERE id = %s", (session["user_id"],))
        user = cur.fetchone()
    finally:
        cur.close()
        conn.close()
    return render_template("settings.html", user=user)


@app.route("/admin", methods=["GET", "POST"])
@role_required("admin")
def admin_panel():
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    try:
        if request.method == "POST":
            commodity_name = request.form.get("commodity_name", "").strip()
            category_group = request.form.get("category_group", "Grains & Cereals").strip()
            market_name = request.form.get("market_name", "Haliyal APMC").strip()
            unit = request.form.get("unit", "Quintal").strip()
            trend = request.form.get("trend", "stable")
            if trend not in ("up", "down", "stable"):
                trend = "stable"

            try:
                min_price = float(request.form.get("min_price", 0))
                max_price = float(request.form.get("max_price", 0))
                modal_price = float(request.form.get("modal_price", 0))
                if not commodity_name or min_price <= 0 or max_price < min_price or modal_price <= 0:
                    raise ValueError("Please enter valid commodity name and positive prices (max >= min).")

                cur.execute("""
                    INSERT INTO market_prices
                    (commodity_name, category_group, market_name, min_price, max_price, modal_price, unit, trend, price_date)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, CURDATE())
                """, (commodity_name, category_group, market_name, min_price, max_price, modal_price, unit, trend))
                conn.commit()
                flash("New APMC market rate published.", "success")
            except ValueError as err:
                flash(str(err), "danger")

        cur.execute("SELECT id, full_name, phone, role, village, is_verified, created_at FROM users ORDER BY created_at DESC")
        users = cur.fetchall()
        cur.execute("""
            SELECT p.*, u.full_name AS farmer_name, c.name AS category_name
            FROM products p
            JOIN users u ON p.farmer_id = u.id
            JOIN categories c ON p.category_id = c.id
            ORDER BY p.created_at DESC
        """)
        products = cur.fetchall()
        cur.execute("SELECT * FROM market_prices ORDER BY price_date DESC, id DESC LIMIT 30")
        prices = cur.fetchall()
    finally:
        cur.close()
        conn.close()
    return render_template("admin.html", users=users, products=products, prices=prices)


@app.route("/admin/user/toggle/<int:user_id>", methods=["POST"])
@role_required("admin")
def admin_toggle_user(user_id):
    if user_id == session["user_id"]:
        flash("You cannot suspend your own admin account.", "warning")
        return redirect(url_for("admin_panel"))

    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("UPDATE users SET is_verified = IF(is_verified = 1, 0, 1) WHERE id = %s", (user_id,))
        conn.commit()
    finally:
        cur.close()
        conn.close()
    flash("User verification status updated.", "info")
    return redirect(url_for("admin_panel"))


@app.route("/admin/product/delete/<int:product_id>", methods=["POST"])
@role_required("admin")
def admin_delete_product(product_id):
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("SELECT image_path FROM products WHERE id = %s", (product_id,))
        row = cur.fetchone()
        if row:
            if row["image_path"].startswith("uploads/"):
                full_img = os.path.join(app.static_folder, row["image_path"])
                if os.path.exists(full_img):
                    os.remove(full_img)
            cur.execute("DELETE FROM products WHERE id = %s", (product_id,))
            conn.commit()
            flash("Product listing removed by admin.", "info")
    finally:
        cur.close()
        conn.close()
    return redirect(url_for("admin_panel"))


@app.route("/admin/market-price/delete/<int:price_id>", methods=["POST"])
@role_required("admin")
def admin_delete_price(price_id):
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM market_prices WHERE id = %s", (price_id,))
        conn.commit()
    finally:
        cur.close()
        conn.close()
    flash("Market price entry removed.", "info")
    return redirect(url_for("admin_panel"))


@app.errorhandler(400)
def bad_request(err):
    return render_template("error.html", code=400, title="Bad Request", message=str(err.description)), 400


@app.errorhandler(404)
def not_found(err):
    return render_template("error.html", code=404, title="Page Not Found", message="The page you requested does not exist."), 404


@app.errorhandler(413)
def file_too_large(err):
    flash("Uploaded image is too large (max 8 MB).", "danger")
    return redirect(request.referrer or url_for("home"))


@app.errorhandler(500)
def internal_error(err):
    return render_template(
        "error.html",
        code=500,
        title="Server Error",
        message="Something went wrong on the server. If this is a new deployment, verify your MySQL environment variables.",
    ), 500


if __name__ == "__main__":
    app.run(
        debug=os.getenv("FLASK_ENV") == "development",
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", 5000)),
    )

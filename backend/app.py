import os
import time
import psycopg2
from flask import Flask, request, jsonify
from psycopg2.extras import RealDictCursor

app = Flask(__name__)

DB_HOST = os.getenv("DB_HOST", "db")
DB_NAME = os.getenv("DB_NAME", "inventorydb")
DB_USER = os.getenv("DB_USER", "inventoryuser")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_PORT = os.getenv("DB_PORT", "5432")


def get_db_connection():
    return psycopg2.connect(
        host=DB_HOST,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        port=DB_PORT,
        cursor_factory=RealDictCursor
    )


def initialize_database():
    for attempt in range(10):
        try:
            conn = get_db_connection()
            cur = conn.cursor()

            cur.execute("""
                CREATE TABLE IF NOT EXISTS products (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(150) NOT NULL,
                    sku VARCHAR(50) UNIQUE NOT NULL,
                    category VARCHAR(100),
                    quantity INTEGER NOT NULL DEFAULT 0
                        CHECK (quantity >= 0),
                    price NUMERIC(10,2) NOT NULL DEFAULT 0
                        CHECK (price >= 0),
                    reorder_level INTEGER NOT NULL DEFAULT 5
                        CHECK (reorder_level >= 0),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            conn.commit()
            cur.close()
            conn.close()
            print("Database initialized successfully")
            return

        except psycopg2.OperationalError:
            print(f"Waiting for database... attempt {attempt + 1}/10")
            time.sleep(3)

    raise RuntimeError("Could not connect to PostgreSQL")


@app.route("/health", methods=["GET"])
def health():
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT 1")
        cur.close()
        conn.close()
        return jsonify({"status": "healthy", "database": "connected"}), 200
    except Exception:
        return jsonify({"status": "unhealthy", "database": "disconnected"}), 503


@app.route("/api/products", methods=["GET"])
def get_products():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM products ORDER BY id DESC")
    products = cur.fetchall()
    cur.close()
    conn.close()

    return jsonify(products), 200


@app.route("/api/products", methods=["POST"])
def create_product():
    data = request.get_json(silent=True) or {}

    required = ["name", "sku", "category", "quantity", "price"]
    missing = [field for field in required if field not in data]

    if missing:
        return jsonify({"error": "Missing fields", "fields": missing}), 400

    try:
        quantity = int(data["quantity"])
        price = float(data["price"])
        reorder_level = int(data.get("reorder_level", 5))

        if quantity < 0 or price < 0 or reorder_level < 0:
            raise ValueError()

    except (ValueError, TypeError):
        return jsonify({"error": "Quantity, price and reorder level must be valid non-negative numbers"}), 400

    try:
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO products
            (name, sku, category, quantity, price, reorder_level)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING *
        """, (
            data["name"], data["sku"], data["category"],
            quantity, price, reorder_level
        ))

        product = cur.fetchone()
        conn.commit()
        cur.close()
        conn.close()

        return jsonify(product), 201

    except psycopg2.IntegrityError:
        conn.rollback()
        cur.close()
        conn.close()
        return jsonify({"error": "SKU already exists"}), 409


@app.route("/api/products/<int:product_id>", methods=["PUT"])
def update_product(product_id):
    data = request.get_json(silent=True) or {}

    required = ["name", "sku", "category", "quantity", "price"]
    missing = [field for field in required if field not in data]

    if missing:
        return jsonify({"error": "Missing fields", "fields": missing}), 400

    try:
        quantity = int(data["quantity"])
        price = float(data["price"])
        reorder_level = int(data.get("reorder_level", 5))

        if quantity < 0 or price < 0 or reorder_level < 0:
            raise ValueError()

    except (ValueError, TypeError):
        return jsonify({"error": "Invalid numeric values"}), 400

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        UPDATE products
        SET name=%s, sku=%s, category=%s, quantity=%s,
            price=%s, reorder_level=%s
        WHERE id=%s
        RETURNING *
    """, (
        data["name"], data["sku"], data["category"],
        quantity, price, reorder_level, product_id
    ))

    product = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()

    if not product:
        return jsonify({"error": "Product not found"}), 404

    return jsonify(product), 200


@app.route("/api/products/<int:product_id>", methods=["DELETE"])
def delete_product(product_id):
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute(
        "DELETE FROM products WHERE id=%s RETURNING id",
        (product_id,)
    )

    deleted = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()

    if not deleted:
        return jsonify({"error": "Product not found"}), 404

    return jsonify({"message": "Product deleted successfully"}), 200


if __name__ == "__main__":
    initialize_database()
    app.run(host="0.0.0.0", port=5000)

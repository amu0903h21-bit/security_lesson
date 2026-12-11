import os
import hmac
import hashlib
import sqlite3

from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector


app = Flask(__name__)

# 環境変数から秘密鍵を取得（未設定時のみ開発用の仮値を使用）
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret-change-me")
NAME_HASH_KEY = os.environ.get("NAME_HASH_KEY", "dev-name-key-change-me")


# -----------------------------
# MySQL接続（環境変数対応）
# -----------------------------

def get_db():
    return mysql.connector.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=int(os.environ.get("DB_PORT", "3306")),
        user=os.environ.get("DB_USER", "root"),
        password=os.environ.get("DB_PASSWORD", ""),
        database=os.environ.get("DB_NAME", "security_lesson"),
        charset="utf8mb4"
    )


# -----------------------------
# 生徒名のハッシュ化
# -----------------------------

def hash_name(name):
    return hmac.new(
        NAME_HASH_KEY.encode("utf-8"),
        name.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()


# -----------------------------
# SQLインジェクション体験用DB
# 実際の生徒DBとは完全に分離
# -----------------------------

def init_lab_db():
    con = sqlite3.connect("sqli_lab.db")

    con.execute("""
        CREATE TABLE IF NOT EXISTS demo_users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            password TEXT NOT NULL
        )
    """)

    count = con.execute(
        "SELECT COUNT(*) FROM demo_users"
    ).fetchone()[0]

    if count == 0:
        con.executemany(
            "INSERT INTO demo_users (username, password) VALUES (?, ?)",
            [
                ("student01", "demo123"),
                ("student02", "demo456"),
                ("teacher", "lesson789")
            ]
        )

    con.commit()
    con.close()


init_lab_db()


# -----------------------------
# トップページ：ログイン
# -----------------------------

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        if "user_id" in session:
            return redirect(url_for("mypage"))
        return render_template("login.html")

    name = request.form.get("name", "").strip()
    user_id = request.form.get("user_id", "").strip()
    password = request.form.get("password", "")

    if not name or not user_id or not password:
        flash("すべての項目を入力してください")
        return redirect(url_for("index"))

    con = get_db()
    cursor = con.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT *
            FROM students
            WHERE student_name_hash = %s
            AND user_id = %s
        """, (hash_name(name), user_id))
        student = cursor.fetchone()
    finally:
        cursor.close()
        con.close()

    if student is None:
        return render_template("failed.html")

    if not check_password_hash(student["password"], password):
        return render_template("failed.html")

    if student["fail_login"] == 1:
        return render_template("failed.html")

    session.clear()
    session["user_id"] = student["user_id"]
    session["name"] = name
    session["team_no"] = student["team_no"]

    return redirect(url_for("mypage"))


# -----------------------------
# 新規登録
# -----------------------------

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        user_id = request.form.get("user_id", "").strip()
        password = request.form.get("password", "")
        team_no = request.form.get("team_no", "")

        if not name or not user_id or not password:
            flash("すべての項目を入力してください")
            return redirect(url_for("register"))

        try:
            team_no = int(team_no)
            if team_no not in range(1, 8):
                raise ValueError
        except ValueError:
            flash("班番号は1～7で入力してください")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("パスワードは8文字以上にしてください")
            return redirect(url_for("register"))

        name_hash = hash_name(name)
        password_hash = generate_password_hash(password)

        con = get_db()
        cursor = con.cursor()

        try:
            cursor.execute("""
                INSERT INTO students
                (student_name_hash, user_id, password, team_no, fail_login)
                VALUES (%s, %s, %s, %s, 0)
            """, (
                name_hash,
                user_id,
                password_hash,
                team_no
            ))
            con.commit()
            flash("アカウントを登録しました！")
            return redirect(url_for("index"))

        except mysql.connector.IntegrityError:
            flash("このユーザIDは既に使用されています")

        finally:
            cursor.close()
            con.close()

    return render_template("register.html")


# -----------------------------
# ログイン処理
# -----------------------------

@app.route("/login", methods=["POST"])
def login():
    name = request.form.get("name", "").strip()
    user_id = request.form.get("user_id", "").strip()
    password = request.form.get("password", "")

    if not name or not user_id or not password:
        flash("すべての項目を入力してください")
        return redirect(url_for("index"))

    con = get_db()
    cursor = con.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT *
            FROM students
            WHERE student_name_hash = %s
            AND user_id = %s
        """, (hash_name(name), user_id))
        student = cursor.fetchone()
    finally:
        cursor.close()
        con.close()

    if student is None:
        return render_template("failed.html")

    if not check_password_hash(student["password"], password):
        return render_template("failed.html")

    if student["fail_login"] == 1:
        return render_template("failed.html")

    session.clear()
    session["user_id"] = student["user_id"]
    session["name"] = name
    session["team_no"] = student["team_no"]

    return redirect(url_for("mypage"))


# -----------------------------
# マイページ
# -----------------------------

@app.route("/mypage")
def mypage():
    if "user_id" not in session:
        return redirect(url_for("index"))

    return render_template(
        "mypage.html",
        name=session["name"],
        user_id=session["user_id"],
        team_no=session["team_no"]
    )


# -----------------------------
# ログアウト
# -----------------------------

@app.route("/logout")
def logout():
    session.clear()
    flash("ログアウトしました")
    return redirect(url_for("index"))


# -----------------------------
# SQLインジェクション体験ページ
# -----------------------------

@app.route("/sqli", methods=["GET", "POST"])
def sqli():
    result = None
    query_text = None
    vulnerable = False

    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        mode = request.form.get("mode", "safe")

        if mode == "vulnerable":
            query_text = (
                "SELECT * FROM demo_users "
                f"WHERE username = '{username}' "
                f"AND password = '{password}'"
            )
            con = sqlite3.connect("sqli_lab.db")
            con.row_factory = sqlite3.Row
            try:
                rows = con.execute(query_text).fetchall()
                result = [dict(row) for row in rows] if rows else []
                vulnerable = True
            except sqlite3.Error:
                result = "SQLの構文エラーが発生しました"
            finally:
                con.close()
        else:
            query_text = (
                "SELECT * FROM demo_users "
                "WHERE username = ? AND password = ?"
            )
            con = sqlite3.connect("sqli_lab.db")
            con.row_factory = sqlite3.Row
            try:
                rows = con.execute(query_text, (username, password)).fetchall()
                result = [dict(row) for row in rows]
            except sqlite3.Error:
                result = "エラーが発生しました"
            finally:
                con.close()

    return render_template(
        "sqli.html",
        result=result,
        query_text=query_text,
        vulnerable=vulnerable
    )


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )

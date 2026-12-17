import os
import hmac
import hashlib
import sqlite3
import secrets
import random
from functools import wraps

import mysql.connector

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)


# ==========================================
# Flask基本設定
# ==========================================

app = Flask(__name__)

app.secret_key = os.environ.get(
    "FLASK_SECRET_KEY",
    "dev-secret-change-me"
)

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=(
        os.environ.get("COOKIE_SECURE", "false").lower() == "true"
    )
)


# ==========================================
# 名前のハッシュ化
# ==========================================

NAME_HASH_KEY = os.environ.get(
    "NAME_HASH_KEY",
    "dev-name-key-change-me"
)


def hash_name(name):
    return hmac.new(
        NAME_HASH_KEY.encode("utf-8"),
        name.strip().encode("utf-8"),
        hashlib.sha256
    ).hexdigest()


# ==========================================
# パスワード組み立て
# ==========================================

ALLOWED_COURSES = {"DC", "BS", "AI"}


def build_register_password(form):
    at_prefix = form.get("at_prefix", "@")
    course_code = form.get("course_code", "DC").strip().upper()
    password_body = form.get("password_body", "")

    if not password_body:
        password_body = form.get("password", "")

    # 「＠」が空の場合は自由記述として入力内容をそのまま使用
    if at_prefix == "":
        return password_body

    # 「@」ありの場合は @ + (DC/BS/AI) + 入力部分を結合
    normalized_at = "@"
    normalized_course = course_code if course_code in ALLOWED_COURSES else "DC"
    return f"{normalized_at}{normalized_course}{password_body}"


# ==========================================
# MySQL接続
# ==========================================

def get_db():
    raw_port = os.environ.get("DB_PORT", "3306")
    port = int(raw_port) if str(raw_port).strip() else 3306

    return mysql.connector.connect(
        host=os.environ.get("DB_HOST"),
        port=port,
        user=os.environ.get("DB_USER"),
        password=os.environ.get("DB_PASSWORD"),
        database=os.environ.get("DB_NAME"),
        charset="utf8mb4",
        ssl_disabled=False
    )


# ==========================================
# SQLインジェクション学習用DB
# ==========================================

def init_lab_db():

    conn = sqlite3.connect("sqli_lab.db")

    conn.execute("""
        CREATE TABLE IF NOT EXISTS demo_users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            password TEXT NOT NULL
        )
    """)

    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM demo_users")
    count = cursor.fetchone()[0]

    if count == 0:
        demo_users = [
            ("student01", "demo123"),
            ("student02", "demo456"),
            ("teacher", "lesson789")
        ]

        cursor.executemany(
            """
            INSERT INTO demo_users (username, password)
            VALUES (?, ?)
            """,
            demo_users
        )

    conn.commit()
    conn.close()


# ==========================================
# CSRF対策
# ==========================================

def get_csrf_token():

    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)

    return session["csrf_token"]


def verify_csrf_token():

    token = request.form.get("csrf_token", "")
    session_token = session.get("csrf_token", "")

    if not token or not session_token:
        return False

    return hmac.compare_digest(token, session_token)


# ==========================================
# 管理者アクセス制限
# ==========================================

def admin_required(func):

    @wraps(func)
    def wrapper(*args, **kwargs):

        if session.get("is_admin") is not True:
            flash("管理者としてログインしてください。")
            return redirect(url_for("admin_login"))

        return func(*args, **kwargs)

    return wrapper


# ==========================================
# 授業用ランダム演出設定（追加）
# ==========================================

LOGIN_DEMO_KEYS = (
    "login_demo_active",
    "login_demo_effect",
    "login_demo_attempts"
)


# ==========================================
# エラー画面からログイン画面に戻る処理（追加）
# ==========================================

@app.route("/return-to-login")
def return_to_login():

    session.pop("user_id", None)
    session.pop("name", None)
    session.pop("team_no", None)

    session["login_demo_active"] = True
    session.pop("login_demo_effect", None)
    session["login_demo_attempts"] = 0

    return redirect(url_for("index"))


# ==========================================
# 通常ログイン画面
# ==========================================

@app.route("/")
def index():
    return render_template(
        "login.html",
        demo_effect=None,
        demo_message=None
    )


# ==========================================
# 通常ログイン処理
# ==========================================

@app.route("/login", methods=["POST"])
def login():

    # ======================================
    # 授業用ランダム演出（追加）
    # ======================================

    if session.get("login_demo_active"):

        effect = session.get("login_demo_effect")

        if effect is None:
            effect = random.randint(1, 3)
            session["login_demo_effect"] = effect

        # 演出を一度だけ表示
        for key in LOGIN_DEMO_KEYS:
            session.pop(key, None)

        return render_template(
            "login.html",
            demo_effect=effect,
            demo_message=None
        )

    # ======================================
    # ここから下は元の通常ログイン処理
    # ======================================

    name = request.form.get("name", "").strip()
    user_id = request.form.get("user_id", "").strip()
    password = request.form.get("password", "")

    if not name or not user_id or not password:
        flash("すべての項目を入力してください。")
        return redirect(url_for("index"))

    name_hash = hash_name(name)

    conn = None
    cursor = None

    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                user_id,
                password,
                team_no,
                fail_login
            FROM students
            WHERE student_name_hash = %s
            AND user_id = %s
            """,
            (name_hash, user_id)
        )

        user = cursor.fetchone()

    except mysql.connector.Error:
        flash("データベース接続中にエラーが発生しました。")
        return redirect(url_for("index"))

    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()

    if user is None:
        flash("名前またはユーザーIDが正しくありません。")
        return redirect(url_for("index"))

    if not check_password_hash(user["password"], password):
        flash("パスワードが正しくありません。")
        return redirect(url_for("index"))

    # 管理者によってログイン停止されている場合
    if int(user["fail_login"]) == 1:
        return render_template("failed.html")

    session.clear()

    session["user_id"] = user["user_id"]
    session["name"] = name
    session["team_no"] = user["team_no"]

    flash("ログインしました！")

    return redirect(url_for("mypage"))


# ==========================================
# 新規登録
# ==========================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "GET":
        return render_template("register.html")

    name = request.form.get("name", "").strip()
    user_id = request.form.get("user_id", "").strip()
    password = build_register_password(request.form)
    team_no = request.form.get("team_no", "")

    if not name or not user_id or not password or not team_no:
        flash("すべての項目を入力してください。")
        return redirect(url_for("register"))

    if len(password) < 8:
        flash("パスワードは8文字以上にしてください。")
        return redirect(url_for("register"))

    try:
        team_no = int(team_no)
    except ValueError:
        flash("チーム番号が正しくありません。")
        return redirect(url_for("register"))

    if team_no < 1 or team_no > 7:
        flash("チーム番号は1〜7で入力してください。")
        return redirect(url_for("register"))

    name_hash = hash_name(name)
    password_hash = generate_password_hash(password)

    conn = None
    cursor = None

    try:
        conn = get_db()
        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO students (
                student_name_hash,
                user_id,
                password,
                team_no,
                fail_login
            )
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                name_hash,
                user_id,
                password_hash,
                team_no,
                0
            )
        )

        conn.commit()

    except mysql.connector.IntegrityError:
        flash("そのユーザーIDはすでに使用されています。")
        return redirect(url_for("register"))

    except mysql.connector.Error:
        if conn is not None:
            conn.rollback()
        flash("登録処理中にデータベースエラーが発生しました。")
        return redirect(url_for("register"))

    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()

    flash("新規登録が完了しました！")

    return redirect(url_for("index"))


# ==========================================
# マイページ
# ==========================================

@app.route("/mypage")
def mypage():

    if "user_id" not in session:
        flash("ログインしてください。")
        return redirect(url_for("index"))

    # 毎回MySQLを確認し、停止されたユーザーを利用不可にする
    conn = None
    cursor = None

    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT fail_login
            FROM students
            WHERE user_id = %s
            """,
            (session["user_id"],)
        )

        user = cursor.fetchone()

    except mysql.connector.Error:
        flash("ユーザー状態の確認中にエラーが発生しました。")
        return redirect(url_for("index"))

    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()

    if user is None or int(user["fail_login"]) == 1:
        session.clear()
        return render_template("failed.html")

    return render_template(
        "mypage.html",
        name=session.get("name"),
        user_id=session.get("user_id"),
        team_no=session.get("team_no")
    )


# ==========================================
# 通常ログアウト
# ==========================================

@app.route("/logout")
def logout():

    session.clear()
    flash("ログアウトしました。")

    return redirect(url_for("index"))


# ==========================================
# SQLインジェクション学習ページ
# ==========================================

@app.route("/sqli", methods=["GET", "POST"])
def sqli():

    result = None
    error = None
    query_text = ""

    mode = request.values.get("mode", "safe")
    vulnerable = (mode == "vulnerable")

    if request.method == "POST":

        username = request.form.get("username", "")
        password = request.form.get("password", "")

        init_lab_db()
        conn = sqlite3.connect("sqli_lab.db")
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        try:

            if vulnerable:

                # 学習専用の脆弱なSQLの例
                query_text = (
                    "SELECT id, username FROM demo_users "
                    "WHERE username = '" + username +
                    "' AND password = '" + password + "'"
                )

                cursor.execute(query_text)

            else:

                # プレースホルダーを使った安全なSQL
                query_text = (
                    "SELECT id, username FROM demo_users "
                    "WHERE username = ? "
                    "AND password = ?"
                )

                cursor.execute(
                    query_text,
                    (username, password)
                )

            rows = cursor.fetchall()
            result = [dict(row) for row in rows]

        except sqlite3.Error:
            error = "SQLの実行中にエラーが発生しました。"

        finally:
            cursor.close()
            conn.close()

    return render_template(
        "sqli.html",
        result=result,
        error=error,
        mode=mode,
        vulnerable=vulnerable,
        query_text=query_text
    )


# ==========================================
# 管理者ログイン画面・処理
# ==========================================

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():

    if request.method == "GET":
        return render_template(
            "admin_login.html",
            csrf_token=get_csrf_token()
        )

    if not verify_csrf_token():
        flash("不正なリクエストです。")
        return redirect(url_for("admin_login"))

    username = request.form.get("username", "")
    password = request.form.get("password", "")

    admin_username = os.environ.get("ADMIN_USERNAME", "")
    admin_password_hash = os.environ.get("ADMIN_PASSWORD_HASH", "")

    if not admin_username or not admin_password_hash:
        flash("管理者の環境変数が設定されていません。")
        return redirect(url_for("admin_login"))

    try:
        username_ok = hmac.compare_digest(
            username,
            admin_username
        )

        password_ok = check_password_hash(
            admin_password_hash,
            password
        )

    except (ValueError, TypeError):
        flash("管理者パスワードのハッシュ設定を確認してください。")
        return redirect(url_for("admin_login"))

    if username_ok and password_ok:

        session.clear()

        session["is_admin"] = True
        session["csrf_token"] = secrets.token_hex(32)

        flash("管理者としてログインしました。")

        return redirect(url_for("admin"))

    flash("管理者IDまたはパスワードが違います。")

    return redirect(url_for("admin_login"))


# ==========================================
# 管理画面
# ==========================================

@app.route("/admin")
@admin_required
def admin():

    conn = None
    cursor = None

    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                id,
                user_id,
                team_no,
                fail_login
            FROM students
            ORDER BY id ASC
            """
        )

        students = cursor.fetchall()

    except mysql.connector.Error:
        flash("ユーザー一覧の取得中にエラーが発生しました。")
        students = []

    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()

    # 状態をテンプレートで扱いやすいように整数化
    for student in students:
        student["fail_login"] = int(student["fail_login"])

    return render_template(
        "admin.html",
        students=students,
        csrf_token=get_csrf_token()
    )


# ==========================================
# ログイン許可・停止の更新処理
# ==========================================

@app.route("/admin/update", methods=["POST"])
@admin_required
def admin_update():

    if not verify_csrf_token():
        flash("不正なリクエストです。")
        return redirect(url_for("admin"))

    student_id = request.form.get("student_id", "")
    action = request.form.get("action", "")

    try:
        student_id = int(student_id)
    except (ValueError, TypeError):
        flash("ユーザー情報が正しくありません。")
        return redirect(url_for("admin"))

    if action == "allow":
        new_status = 0

    elif action == "block":
        new_status = 1

    else:
        flash("不正な操作です。")
        return redirect(url_for("admin"))

    conn = None
    cursor = None

    try:
        conn = get_db()
        cursor = conn.cursor()

        # 対象ユーザーが存在するか確認
        cursor.execute(
            "SELECT id FROM students WHERE id = %s",
            (student_id,)
        )

        student = cursor.fetchone()

        if student is None:
            flash("対象のユーザーが見つかりませんでした。")
            return redirect(url_for("admin"))

        # fail_loginを更新
        cursor.execute(
            """
            UPDATE students
            SET fail_login = %s
            WHERE id = %s
            """,
            (new_status, student_id)
        )

        conn.commit()

        if new_status == 1:
            flash("ログインを停止しました。")
        else:
            flash("ログインを許可しました。")

    except mysql.connector.Error:
        if conn is not None:
            conn.rollback()
        flash("データベースの更新に失敗しました。")

    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()

    return redirect(url_for("admin"))


# ==========================================
# 管理者ログアウト
# ==========================================

@app.route("/admin/logout", methods=["POST"])
@admin_required
def admin_logout():

    if not verify_csrf_token():
        flash("不正なリクエストです。")
        return redirect(url_for("admin"))

    session.clear()

    flash("管理者からログアウトしました。")

    return redirect(url_for("admin_login"))


# ==========================================
# ローカル起動
# ==========================================

if __name__ == "__main__":

    init_lab_db()

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )

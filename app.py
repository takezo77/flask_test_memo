"""
===============================================
Flask メモ帳アプリ - 学習用サンプル
===============================================

【学習ポイント】
1. ルーティング - @app.route() でURLとHTTPメソッドを定義
2. テンプレートエンジン - Jinja2を使ったHTMLレンダリング
3. リクエスト処理 - request.form, request.args
4. レスポンス処理 - redirect(), url_for(), render_template()
5. データベース - SQLite3を使ったCRUD操作
"""

from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
from functools import wraps

# ===== アプリケーション初期化 =====
app = Flask(__name__)
app.secret_key = "secret-key"  # セッション用の秘密鍵
DB_PATH = "unified.db"


# ===== データベース接続 =====
def get_db():
    """
    SQLite3データベースへの接続を取得
    row_factory = sqlite3.Row で辞書風アクセスが可能になる
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # これにより memo['title'] のようにアクセス可能
    return conn


# ===== デコレータ（関数を装飾する関数）=====
def login_required(f):
    """
    ログイン必須のデコレータ
    - @login_required をルートに付けると、未ログイン時はログイン画面へリダイレクト
    - デコレータは関数をラップして追加機能を付与するパターン
    """
    @wraps(f)  # 元の関数名を保持
    def wrapper(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


# ===== データベース初期化 =====
def init_db():
    """
    テーブルが存在しない場合に作成
    CREATE TABLE IF NOT EXISTS で安全に初期化
    """
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS memos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


# =============================================
# ルーティング（Route）
# =============================================

# ----- ログイン処理 -----
@app.route("/login", methods=["GET", "POST"])
def login():
    """
    【学習ポイント: HTTPメソッドの使い分け】
    - GET: ログインページを表示
    - POST: ログイン処理を実行
    
    request.method でHTTPメソッドを判定
    request.form でフォームデータを取得
    """
    if request.method == "POST":
        # フォームからパスワードを取得
        password = request.form["password"]
        
        if password == "secret":
            session["logged_in"] = True
            return redirect(url_for("index"))
        else:
            return render_template("login.html", error="パスワードが違います")
    
    # GETリクエスト時はログインページを表示
    return render_template("login.html")


# ----- ログアウト処理 -----
@app.route("/logout")
def logout():
    """
    session.clear() でセッションをクリア
    """
    session.clear()
    return redirect(url_for("login"))


# ----- トップページ -----
@app.route("/")
@login_required
def index():
    """
    【学習ポイント: デコレータの適用】
    @login_required をつけると、未ログイン時にログイン画面へ
    """
    return render_template("index.html")


# ----- 一覧表示（Read）-----
@app.route("/memos")
@login_required
def memo_list():
    """
    【学習ポイント: データベースからの読み取り】
    SELECT * FROM memos で全件取得
    fetchall() でリストとして取得
    """
    conn = get_db()
    memos = conn.execute("SELECT * FROM memos ORDER BY created_at DESC").fetchall()
    conn.close()
    return render_template("memo_list.html", memos=memos)


# ----- 詳細表示（Read - 単一）-----
@app.route("/memos/<int:id>")
@login_required
def memo_detail(id):
    """
    【学習ポイント: URLパラメータ】
    <int:id> でURLからパラメータを取得
    /memos/1 → id=1 として受け取る
    """
    conn = get_db()
    # プレースホルダー (?) でSQLインジェクション対策
    memo = conn.execute("SELECT * FROM memos WHERE id = ?", (id,)).fetchone()
    conn.close()
    
    if memo is None:
        return "メモが見つかりません", 404
    
    return render_template("memo_detail.html", memo=memo)


# ----- 新規作成（Create）-----
@app.route("/memos/new", methods=["GET", "POST"])
@login_required
def memo_new():
    """
    【学習ポイント: フォーム処理とCRUD（Create）】
    - GET: フォーム表示
    - POST: データ登録
    
    request.form.get() で値取得（キーがなくてもエラーにならない）
    """
    if request.method == "POST":
        title = request.form.get("title")
        content = request.form.get("content")
        
        # バリデーション
        if not title:
            return render_template("memo_form.html", error="タイトルは必須です")
        
        conn = get_db()
        conn.execute(
            "INSERT INTO memos (title, content) VALUES (?, ?)",
            (title, content)
        )
        conn.commit()
        conn.close()
        
        return redirect(url_for("memo_list"))
    
    return render_template("memo_form.html")


# ----- 編集（Update）-----
@app.route("/memos/<int:id>/edit", methods=["GET", "POST"])
@login_required
def memo_edit(id):
    """
    【学習ポイント: CRUD（Update）】
    UPDATE文でデータを更新
    """
    conn = get_db()
    
    if request.method == "POST":
        title = request.form["title"]
        content = request.form["content"]
        
        conn.execute(
            "UPDATE memos SET title = ?, content = ? WHERE id = ?",
            (title, content, id)
        )
        conn.commit()
        conn.close()
        return redirect(url_for("memo_detail", id=id))
    
    # 編集対象のメモを取得
    memo = conn.execute("SELECT * FROM memos WHERE id = ?", (id,)).fetchone()
    conn.close()
    
    if memo is None:
        return "メモが見つかりません", 404
    
    return render_template("memo_form.html", memo=memo)


# ----- 削除（Delete）-----
@app.route("/memos/<int:id>/delete", methods=["POST"])
@login_required
def memo_delete(id):
    """
    【学習ポイント: CRUD（Delete）とPOSTメソッド】
    削除は副作用があるのでPOSTで受ける（GETは避ける）
    """
    conn = get_db()
    conn.execute("DELETE FROM memos WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for("memo_list"))


# ===== アプリケーション起動 =====
if __name__ == "__main__":
    init_db()
    print("=" * 50)
    print("Flask メモ帳アプリを起動中...")
    print("URL: http://127.0.0.1:5001")
    print("パスワード: secret")
    print("=" * 50)
    app.run(debug=True)

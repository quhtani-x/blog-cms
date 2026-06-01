import os
import sqlite3
from datetime import datetime
from functools import wraps

from flask import (Flask, g, render_template, request, redirect,
                   url_for, session, flash, abort)
from werkzeug.security import generate_password_hash, check_password_hash

# a blog / cms. authors log in and write posts, anyone can read them and
# leave comments. posts and comments live in sqlite.

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-key-change-me")
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "blog.db")


def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close(exc):
    conn = g.pop("db", None)
    if conn:
        conn.close()


def init_db():
    conn = sqlite3.connect(DB)
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            author_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            body TEXT NOT NULL,
            created TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            body TEXT NOT NULL,
            created TEXT NOT NULL
        );
    """)
    conn.commit()
    conn.close()


def login_required(view):
    @wraps(view)
    def wrapped(*a, **k):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(*a, **k)
    return wrapped


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


# ---------- public pages ----------

@app.route("/")
def index():
    # newest posts first, join to get the author name
    posts = db().execute(
        "SELECT posts.*, users.username FROM posts "
        "JOIN users ON users.id = posts.author_id ORDER BY posts.id DESC"
    ).fetchall()
    return render_template("index.html", posts=posts)


@app.route("/post/<int:pid>")
def post(pid):
    row = db().execute(
        "SELECT posts.*, users.username FROM posts "
        "JOIN users ON users.id = posts.author_id WHERE posts.id=?", (pid,)
    ).fetchone()
    if not row:
        abort(404)
    comments = db().execute(
        "SELECT * FROM comments WHERE post_id=? ORDER BY id", (pid,)
    ).fetchall()
    return render_template("post.html", post=row, comments=comments)


@app.route("/post/<int:pid>/comment", methods=["POST"])
def comment(pid):
    # anyone can comment, just need a name and text
    name = request.form["name"].strip() or "anon"
    body = request.form["body"].strip()
    if body:
        db().execute(
            "INSERT INTO comments (post_id, name, body, created) VALUES (?,?,?,?)",
            (pid, name, body, now()))
        db().commit()
    return redirect(url_for("post", pid=pid))


# ---------- auth ----------

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        try:
            db().execute(
                "INSERT INTO users (username, password) VALUES (?,?)",
                (request.form["username"],
                 generate_password_hash(request.form["password"])))
            db().commit()
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("username taken")
    return render_template("auth.html", mode="register")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = db().execute("SELECT * FROM users WHERE username=?",
                            (request.form["username"],)).fetchone()
        if user and check_password_hash(user["password"], request.form["password"]):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("index"))
        flash("wrong login")
    return render_template("auth.html", mode="login")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


# ---------- writing posts ----------

@app.route("/new", methods=["GET", "POST"])
@login_required
def new_post():
    if request.method == "POST":
        cur = db().execute(
            "INSERT INTO posts (author_id, title, body, created) VALUES (?,?,?,?)",
            (session["user_id"], request.form["title"], request.form["body"], now()))
        db().commit()
        return redirect(url_for("post", pid=cur.lastrowid))
    return render_template("edit.html")


@app.route("/post/<int:pid>/delete", methods=["POST"])
@login_required
def delete_post(pid):
    # only the author can delete their own post
    row = db().execute("SELECT * FROM posts WHERE id=?", (pid,)).fetchone()
    if row and row["author_id"] == session["user_id"]:
        db().execute("DELETE FROM posts WHERE id=?", (pid,))
        db().execute("DELETE FROM comments WHERE post_id=?", (pid,))
        db().commit()
    return redirect(url_for("index"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)

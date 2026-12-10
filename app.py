import os
import sqlite3
import uuid
from functools import wraps

from flask import (
    Flask, render_template, request, redirect, url_for, abort,
    session, flash, send_from_directory
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)

# Used to sign the login cookie. Change this to your own long random text.
app.secret_key = os.environ.get("SECRET_KEY", "change-this-to-a-long-random-text")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "database.db")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Upload rules
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB
ALLOWED_EXTENSIONS = {
    "pdf", "png", "jpg", "jpeg", "gif", "txt", "doc", "docx", "ppt", "pptx"
}
INLINE_EXTENSIONS = {"pdf", "png", "jpg", "jpeg", "gif", "txt"}  # open in browser


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            title TEXT NOT NULL,
            content TEXT,
            subject TEXT,
            tags TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS resources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            kind TEXT NOT NULL,
            url TEXT,
            stored_name TEXT,
            original_name TEXT,
            subject TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Upgrade an older database that is missing some columns
    columns = [row["name"] for row in conn.execute("PRAGMA table_info(notes)")]
    if "tags" not in columns:
        conn.execute("ALTER TABLE notes ADD COLUMN tags TEXT DEFAULT ''")
    if "user_id" not in columns:
        conn.execute("ALTER TABLE notes ADD COLUMN user_id INTEGER")

    conn.commit()
    conn.close()


def clean_tags(raw):
    """Turn ' Flask, Web ,flask ' into 'flask,web'."""
    tags = []
    for part in raw.split(","):
        tag = part.strip().lower()
        if tag and tag not in tags:
            tags.append(tag)
    return ",".join(tags)


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def login_required(view):
    """Send people who are not logged in to the login page."""
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped_view


@app.errorhandler(413)
def file_too_large(error):
    flash("That file is too large. The limit is 10 MB.", "error")
    return redirect(url_for("add_resource"))


# ---------- Account pages ----------

@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("home"))

    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        confirm = request.form["confirm"]

        error = None
        if not name or not email or not password:
            error = "Please fill in all the fields."
        elif len(password) < 8:
            error = "Password must be at least 8 characters."
        elif password != confirm:
            error = "The two passwords do not match."

        if error is None:
            conn = get_db()
            is_first_user = conn.execute(
                "SELECT COUNT(*) FROM users"
            ).fetchone()[0] == 0

            try:
                cursor = conn.execute(
                    "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                    (name, email, generate_password_hash(password)),
                )
                new_user_id = cursor.lastrowid

                # The very first account takes over the notes made before login existed
                if is_first_user:
                    conn.execute(
                        "UPDATE notes SET user_id = ? WHERE user_id IS NULL",
                        (new_user_id,),
                    )

                conn.commit()
                conn.close()
                flash("Account created. Please log in.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                conn.close()
                error = "That email is already registered."

        flash(error, "error")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("home"))

    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()
        conn.close()

        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Wrong email or password.", "error")
        else:
            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            return redirect(url_for("home"))

    return render_template("login.html")


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


# ---------- Notes pages ----------

@app.route("/")
@login_required
def home():
    user_id = session["user_id"]
    q = request.args.get("q", "").strip()
    subject = request.args.get("subject", "").strip()
    tag = request.args.get("tag", "").strip().lower()

    query = "SELECT * FROM notes WHERE user_id = ?"
    params = [user_id]

    if q:
        query += " AND (title LIKE ? OR content LIKE ? OR tags LIKE ?)"
        like = "%" + q + "%"
        params += [like, like, like]

    if subject:
        query += " AND subject = ?"
        params.append(subject)

    if tag:
        query += " AND ',' || COALESCE(tags, '') || ',' LIKE ?"
        params.append("%," + tag + ",%")

    query += " ORDER BY id DESC"

    conn = get_db()
    notes = conn.execute(query, params).fetchall()

    subject_rows = conn.execute(
        "SELECT DISTINCT subject FROM notes "
        "WHERE user_id = ? AND subject IS NOT NULL AND subject != '' "
        "ORDER BY subject",
        (user_id,),
    ).fetchall()
    subjects = [row["subject"] for row in subject_rows]

    tag_rows = conn.execute(
        "SELECT tags FROM notes WHERE user_id = ? AND tags IS NOT NULL AND tags != ''",
        (user_id,),
    ).fetchall()
    conn.close()

    all_tags = sorted({t for row in tag_rows for t in row["tags"].split(",") if t})

    return render_template(
        "index.html",
        notes=notes,
        subjects=subjects,
        all_tags=all_tags,
        q=q,
        subject=subject,
        tag=tag,
    )


@app.route("/add", methods=["GET", "POST"])
@login_required
def add_note():
    if request.method == "POST":
        title = request.form["title"].strip()
        content = request.form["content"].strip()
        subject = request.form["subject"].strip()
        tags = clean_tags(request.form.get("tags", ""))

        if title:
            conn = get_db()
            conn.execute(
                "INSERT INTO notes (user_id, title, content, subject, tags) "
                "VALUES (?, ?, ?, ?, ?)",
                (session["user_id"], title, content, subject, tags),
            )
            conn.commit()
            conn.close()

        return redirect(url_for("home"))

    return render_template("add.html")


@app.route("/edit/<int:note_id>", methods=["GET", "POST"])
@login_required
def edit_note(note_id):
    conn = get_db()
    note = conn.execute(
        "SELECT * FROM notes WHERE id = ? AND user_id = ?",
        (note_id, session["user_id"]),
    ).fetchone()

    if note is None:
        conn.close()
        abort(404)

    if request.method == "POST":
        title = request.form["title"].strip()
        content = request.form["content"].strip()
        subject = request.form["subject"].strip()
        tags = clean_tags(request.form.get("tags", ""))

        if title:
            conn.execute(
                "UPDATE notes SET title = ?, content = ?, subject = ?, tags = ? "
                "WHERE id = ? AND user_id = ?",
                (title, content, subject, tags, note_id, session["user_id"]),
            )
            conn.commit()

        conn.close()
        return redirect(url_for("home"))

    conn.close()
    return render_template("edit.html", note=note)


@app.route("/delete/<int:note_id>", methods=["POST"])
@login_required
def delete_note(note_id):
    conn = get_db()
    conn.execute(
        "DELETE FROM notes WHERE id = ? AND user_id = ?",
        (note_id, session["user_id"]),
    )
    conn.commit()
    conn.close()
    return redirect(url_for("home"))


# ---------- Resources pages ----------

@app.route("/resources")
@login_required
def resources():
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM resources WHERE user_id = ? ORDER BY id DESC",
        (session["user_id"],),
    ).fetchall()
    conn.close()
    return render_template("resources.html", resources=rows)


@app.route("/resources/add", methods=["GET", "POST"])
@login_required
def add_resource():
    if request.method == "POST":
        title = request.form["title"].strip()
        subject = request.form["subject"].strip()
        url = request.form.get("url", "").strip()
        file = request.files.get("file")
        has_file = file is not None and file.filename != ""

        error = None
        if not title:
            error = "Please enter a title."
        elif has_file and url:
            error = "Please give either a link or a file, not both."
        elif not has_file and not url:
            error = "Please enter a link or choose a file."
        elif has_file and not allowed_file(file.filename):
            error = "That file type is not allowed. Use PDF, image, TXT, Word or PowerPoint."

        if error:
            flash(error, "error")
            return render_template("add_resource.html")

        conn = get_db()

        if has_file:
            ext = file.filename.rsplit(".", 1)[1].lower()
            original_name = secure_filename(file.filename)
            if not original_name or "." not in original_name:
                original_name = "file." + ext
            stored_name = uuid.uuid4().hex + "." + ext
            file.save(os.path.join(UPLOAD_FOLDER, stored_name))

            conn.execute(
                "INSERT INTO resources "
                "(user_id, title, kind, stored_name, original_name, subject) "
                "VALUES (?, ?, 'file', ?, ?, ?)",
                (session["user_id"], title, stored_name, original_name, subject),
            )
        else:
            # Only allow web links, and add https:// if the user forgot it
            if not url.lower().startswith(("http://", "https://")):
                url = "https://" + url
            conn.execute(
                "INSERT INTO resources (user_id, title, kind, url, subject) "
                "VALUES (?, ?, 'link', ?, ?)",
                (session["user_id"], title, url, subject),
            )

        conn.commit()
        conn.close()
        flash("Resource saved.", "success")
        return redirect(url_for("resources"))

    return render_template("add_resource.html")


@app.route("/resources/<int:resource_id>/file")
@login_required
def open_resource_file(resource_id):
    conn = get_db()
    row = conn.execute(
        "SELECT * FROM resources WHERE id = ? AND user_id = ? AND kind = 'file'",
        (resource_id, session["user_id"]),
    ).fetchone()
    conn.close()

    if row is None:
        abort(404)

    ext = row["stored_name"].rsplit(".", 1)[1].lower()
    return send_from_directory(
        UPLOAD_FOLDER,
        row["stored_name"],
        as_attachment=ext not in INLINE_EXTENSIONS,
        download_name=row["original_name"],
    )


@app.route("/resources/<int:resource_id>/delete", methods=["POST"])
@login_required
def delete_resource(resource_id):
    conn = get_db()
    row = conn.execute(
        "SELECT * FROM resources WHERE id = ? AND user_id = ?",
        (resource_id, session["user_id"]),
    ).fetchone()

    if row is not None:
        conn.execute("DELETE FROM resources WHERE id = ?", (resource_id,))
        conn.commit()

        if row["kind"] == "file" and row["stored_name"]:
            try:
                os.remove(os.path.join(UPLOAD_FOLDER, row["stored_name"]))
            except OSError:
                pass

    conn.close()
    flash("Resource deleted.", "success")
    return redirect(url_for("resources"))

init_db()

if __name__ == "__main__":
    app.run(debug=True)
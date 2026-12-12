from __future__ import annotations

from datetime import date, datetime
import os
import sqlite3

from flask import (
    Flask,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

app = Flask(__name__)
app.config["DATABASE"] = os.environ.get(
    "DATABASE_PATH", os.path.join(BASE_DIR, "tasks.db")
)
app.secret_key = os.environ.get(
    "SECRET_KEY", "dev-secret-key-change-in-production"
)


def get_db() -> sqlite3.Connection:
    """Return a SQLite connection for the current request context."""
    if "db" not in g:
        db_path = app.config["DATABASE"]
        db_dir = os.path.dirname(db_path)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)
        g.db = sqlite3.connect(db_path)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception: BaseException | None = None) -> None:
    """Close the request's database connection when the context ends."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db() -> None:
    """Create the tasks table if it does not already exist."""
    db = get_db()
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            due_date TEXT NOT NULL,
            completed INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    db.commit()


@app.before_request
def ensure_db_initialized() -> None:
    """Ensure the SQLite table exists before handling non-static requests."""
    if request.endpoint not in ("static", "health"):
        init_db()


@app.template_filter("format_date")
def format_date(date_str: str) -> str:
    """Format an ISO YYYY-MM-DD date string for readable display."""
    try:
        parsed = datetime.strptime(date_str, "%Y-%m-%d")
        return parsed.strftime("%b %d, %Y")
    except ValueError:
        return date_str


@app.route("/", methods=["GET"])
def index():
    """Display the Student Task Planner homepage and task summary."""
    db = get_db()
    tasks = db.execute(
        """
        SELECT id, title, due_date, completed, created_at
        FROM tasks
        ORDER BY completed ASC, due_date ASC, id ASC
        """
    ).fetchall()

    total_tasks = len(tasks)
    completed_tasks = sum(1 for task in tasks if task["completed"])
    pending_tasks = total_tasks - completed_tasks
    today = date.today().isoformat()

    return render_template(
        "index.html",
        tasks=tasks,
        total_tasks=total_tasks,
        pending_tasks=pending_tasks,
        completed_tasks=completed_tasks,
        today=today,
    )


@app.route("/add", methods=["POST"])
def add_task():
    """Add a new study task with a title and due date."""
    title = request.form.get("title", "").strip()
    due_date = request.form.get("due_date", "").strip()

    if not title:
        flash("Please enter a study task name.", "error")
        return redirect(url_for("index"))

    if len(title) > 200:
        flash("Task name must be 200 characters or fewer.", "error")
        return redirect(url_for("index"))

    try:
        datetime.strptime(due_date, "%Y-%m-%d")
    except ValueError:
        flash("Please choose a valid due date.", "error")
        return redirect(url_for("index"))

    db = get_db()
    db.execute(
        "INSERT INTO tasks (title, due_date, completed) VALUES (?, ?, 0)",
        (title, due_date),
    )
    db.commit()
    flash("Study task added!", "success")
    return redirect(url_for("index"))


@app.route("/complete/<int:task_id>", methods=["POST"])
def complete_task(task_id: int):
    """Toggle a task between pending and completed."""
    db = get_db()
    task = db.execute(
        "SELECT id, completed FROM tasks WHERE id = ?", (task_id,)
    ).fetchone()
    if task is None:
        flash("Task not found.", "error")
        return redirect(url_for("index"))

    new_status = 0 if task["completed"] else 1
    db.execute(
        "UPDATE tasks SET completed = ? WHERE id = ?", (new_status, task_id)
    )
    db.commit()

    if new_status == 1:
        flash("Task marked as completed!", "success")
    else:
        flash("Task moved back to pending.", "success")
    return redirect(url_for("index"))


@app.route("/delete/<int:task_id>", methods=["POST"])
def delete_task(task_id: int):
    """Delete a study task permanently."""
    db = get_db()
    cursor = db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    db.commit()

    if cursor.rowcount == 0:
        flash("Task not found.", "error")
    else:
        flash("Task deleted.", "success")
    return redirect(url_for("index"))


@app.route("/health", methods=["GET"])
def health():
    """Return a simple health status for monitoring."""
    try:
        init_db()
        db = get_db()
        db.execute("SELECT 1").fetchone()
        return jsonify({"status": "healthy"}), 200
    except sqlite3.Error:
        return jsonify({"status": "unhealthy"}), 500


if __name__ == "__main__":
    with app.app_context():
        init_db()
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)

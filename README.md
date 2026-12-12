# Student Task Planner

A beginner-friendly **Student Task Planner** web application built with Python, Flask, SQLite, HTML, and CSS.

## Features

- Add study tasks with a task name and due date
- View all tasks in a clean, responsive layout with status badges (`Pending`, `Due Today`, `Overdue`, `Completed`)
- Mark tasks as completed (or undo back to pending)
- Delete tasks
- Track live summary counts (Total, Pending, Completed) and study progress
- Persistent SQLite storage (`tasks.db`) across app restarts
- `/health` endpoint returning JSON health status (`{"status": "healthy"}`)

## Project Structure

```text
.
├── app.py
├── requirements.txt
├── test_app.py
├── static/
│   └── style.css
└── templates/
    └── index.html
```

## Quick Start

1. Create and activate a virtual environment (optional, recommended):

   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Run the application:

   ```bash
   python app.py
   ```

4. Open in your browser:

   - Homepage: `http://127.0.0.1:5000/`
   - Health Check: `http://127.0.0.1:5000/health`

## Running Tests

```bash
python -m unittest -v test_app.py
```

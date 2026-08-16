"""
Flask Application
Admin dashboard for the Smart Entry-Exit Management System.
"""

import os
import base64
import json
from pathlib import Path
from functools import wraps
from datetime import datetime

from flask import (Flask, render_template, Response, request,
                   redirect, url_for, session, jsonify, flash)

from modules.tracking_engine import TrackingEngine

# ─── App Setup ────────────────────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = "smart_entry_admin_secret_2024"

# ─── Config ────────────────────────────────────────────────────────────────────
ADMIN_USER = "admin"
ADMIN_PASS = "admin123"
DATASET_PATH = "dataset"
LOG_DIR = "logs"

# Camera sources - modify these to match your setup
ENTRY_CAM_SOURCE = 0           # Laptop webcam (index 0)
EXIT_CAM_SOURCE = "http://192.168.137.137:8080/video"   # Set to IP URL e.g. "http://192.168.1.100:8080/video"
                               # or another index e.g. 1

# ─── Initialize Engine ────────────────────────────────────────────────────────
engine = TrackingEngine(
    entry_source=ENTRY_CAM_SOURCE,
    exit_source=EXIT_CAM_SOURCE,
    dataset_path=DATASET_PATH,
    log_dir=LOG_DIR
)


# ─── Auth Decorator ───────────────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


# ─── Routes ───────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    if session.get("logged_in"):
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        if username == ADMIN_USER and password == ADMIN_PASS:
            session["logged_in"] = True
            session["username"] = username
            engine.start()
            return redirect(url_for("dashboard"))
        else:
            error = "Invalid credentials. Please try again."
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    data = engine.get_dashboard_data()
    return render_template("dashboard.html", data=data, page="dashboard")


@app.route("/live")
@login_required
def live():
    return render_template("live.html", page="live")


@app.route("/entry_view")
@login_required
def entry_view():
    return render_template("entry_view.html", page="entry_view")


@app.route("/exit_view")
@login_required
def exit_view():
    return render_template("exit_view.html", page="exit_view")


@app.route("/database")
@login_required
def database():
    import base64
    from pathlib import Path

    users = engine.recognizer.get_registered_users()
    user_data = []

    for name in users:
        try:
            count = engine.recognizer.get_user_image_count(name)
            state = engine.state_manager.get_state(name)
            img_path = engine.recognizer.get_user_sample_image_path(name)

            img_b64 = None

            if img_path and Path(img_path).exists():
                with open(img_path, "rb") as f:
                    img_b64 = base64.b64encode(f.read()).decode("utf-8")

            user_data.append({
                "name": name,
                "image_count": count,
                "state": state,
                "thumbnail": img_b64
            })

        except Exception as e:
            print(f"[DATABASE ERROR] {name}: {e}")

    return render_template("database.html", users=user_data, page="database")

@app.route("/logs")
@login_required
def logs():
    entry_logs = engine.state_manager.get_entry_logs(200)
    exit_logs = engine.state_manager.get_exit_logs(200)
    return render_template("logs.html",
                           entry_logs=entry_logs,
                           exit_logs=exit_logs,
                           page="logs")


@app.route("/register", methods=["GET", "POST"])
@login_required
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if not name:
            flash("Please enter a valid name.", "error")
            return redirect(url_for("register"))
        
        # Sanitize name
        name = "".join(c for c in name if c.isalnum() or c in " _-").strip()
        name = name.replace(" ", "_")
        
        if not name:
            flash("Invalid name. Use letters, numbers, spaces, hyphens.", "error")
            return redirect(url_for("register"))
        
        success, count = engine.capture_registration_frames(name, count=8)
        if success:
            flash(f"✓ Successfully registered '{name}' with {count} images!", "success")
        else:
            flash(f"✗ Registration failed. Make sure face is visible in Entry Camera.", "error")
        
        return redirect(url_for("register"))
    
    return render_template("register.html", page="register")


@app.route("/register_from_upload", methods=["POST"])
@login_required
def register_from_upload():
    """Register a person from uploaded images."""
    import cv2
    import numpy as np
    
    name = request.form.get("name", "").strip().replace(" ", "_")
    if not name:
        return jsonify({"success": False, "message": "Name required"})
    
    files = request.files.getlist("images")
    if not files:
        return jsonify({"success": False, "message": "No images uploaded"})
    
    images = []
    for f in files:
        data = np.frombuffer(f.read(), np.uint8)
        img = cv2.imdecode(data, cv2.IMREAD_COLOR)
        if img is not None:
            images.append(img)
    
    if not images:
        return jsonify({"success": False, "message": "Could not read images"})
    
    success = engine.recognizer.register_person(name, images)
    if success:
        return jsonify({"success": True, "message": f"Registered '{name}' with {len(images)} images"})
    return jsonify({"success": False, "message": "Registration failed"})


# ─── Video Streams ─────────────────────────────────────────────────────────────

@app.route("/stream/entry")
@login_required
def stream_entry():
    return Response(
        engine.get_entry_stream(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )


@app.route("/stream/exit")
@login_required
def stream_exit():
    return Response(
        engine.get_exit_stream(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )


# ─── API Endpoints ─────────────────────────────────────────────────────────────

@app.route("/api/dashboard_data")
@login_required
def api_dashboard_data():
    data = engine.get_dashboard_data()
    # Convert to JSON-serializable
    return jsonify({
        "summary": data["summary"],
        "recent_events": data["recent_events"],
        "entry_detections": data["entry_detections"],
        "exit_detections": data["exit_detections"],
        "entry_cam_online": data["entry_cam_online"],
        "exit_cam_online": data["exit_cam_online"],
        "registered_users_count": len(data["registered_users"]),
        "timestamp": datetime.now().strftime("%H:%M:%S")
    })


@app.route("/api/states")
@login_required
def api_states():
    states = engine.state_manager.get_all_states()
    return jsonify(states)


@app.route("/api/delete_user/<name>", methods=["POST"])
@login_required
def delete_user(name):
    """Delete a registered user."""
    import shutil
    person_dir = Path(DATASET_PATH) / name
    if person_dir.exists():
        shutil.rmtree(person_dir)
        engine.reload_recognizer()
        return jsonify({"success": True, "message": f"Deleted user: {name}"})
    return jsonify({"success": False, "message": "User not found"})


@app.route("/api/entry_logs")
@login_required
def api_entry_logs():
    logs = engine.state_manager.get_entry_logs(100)
    return jsonify(logs)


@app.route("/api/exit_logs")
@login_required
def api_exit_logs():
    logs = engine.state_manager.get_exit_logs(100)
    return jsonify(logs)


# ─── Run ────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 60)
    print("  Smart Entry-Exit Management System")
    print("  Admin Dashboard: http://localhost:5000")
    print("  Default Login: admin / admin123")
    print("=" * 60)
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)

import os
import csv
import requests
from datetime import datetime
from flask import Flask, render_template, Response, redirect, request, session, jsonify
from dotenv import load_dotenv
from camera_worker import CameraWorker, camera_frames
from location_engine import get_location_risk
# ... your existing imports ...

from auto_alert_checker import *   # ← add this line (starts the background thread)
# ================= LOAD ENV =================

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

# ================= APP =================

app = Flask(__name__)
app.secret_key = "super_secret_key"

# ================= USERS =================

USERS = {
    "authority": {"password": "admin123", "role": "authority"},
    "user": {"password": "1234", "role": "user"}
}

# ================= CAMERA =================

camera_sources = {"CAM1": 1}
workers = []

for cam_id, source in camera_sources.items():
    worker = CameraWorker(cam_id, source)
    worker.start()
    workers.append(worker)

# ================= LOG FILE =================

LOG_FILE = "alerts_log.csv"

if not os.path.exists(LOG_FILE):
    with open(LOG_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Time", "Camera", "Message"])

# ================= TELEGRAM (improved) =================

def send_telegram(message):
    if not BOT_TOKEN or not CHAT_ID:
        print("[TELEGRAM] ERROR: BOT_TOKEN or CHAT_ID is missing in .env file")
        return False, "Missing BOT_TOKEN or CHAT_ID"

    try:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
        payload = {
            "chat_id": CHAT_ID,
            "text": message,
            "parse_mode": "Markdown"
        }
        r = requests.post(url, data=payload, timeout=10)

        if r.status_code == 200 and r.json().get("ok") is True:
            print("[TELEGRAM] SUCCESS →", message)
            return True, "Message sent"
        else:
            error_info = r.text if len(r.text) < 300 else r.text[:280] + "..."
            print(f"[TELEGRAM] FAILED → HTTP {r.status_code}: {error_info}")
            return False, f"HTTP {r.status_code}: {error_info}"

    except requests.exceptions.RequestException as e:
        print("[TELEGRAM] REQUEST EXCEPTION:", str(e))
        return False, str(e)
    except Exception as e:
        print("[TELEGRAM] GENERAL EXCEPTION:", str(e))
        return False, str(e)

# ================= LOGIN =================

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        if username in USERS and USERS[username]["password"] == password:
            session["role"] = USERS[username]["role"]
            return redirect("/authority" if session["role"] == "authority" else "/user")

    return render_template("login.html")

# ================= DASHBOARDS =================

@app.route("/authority")
def authority_dashboard():
    if session.get("role") != "authority":
        return redirect("/")
    return render_template("dashboard.html")

@app.route("/user")
def user_dashboard():
    if session.get("role") != "user":
        return redirect("/")
    return render_template("user_dashboard.html")

# ================= SEARCH =================

@app.route("/search", methods=["GET"])
def search_location():
    if session.get("role") != "user":
        return redirect("/")

    location = request.args.get("location", "").strip()
    if not location:
        return render_template("user_dashboard.html")

    result = get_location_risk(location)
    return render_template(
        "search_result.html",
        location=result["location"],
        risk=result["level"]
    )

# ================= MANUAL ALERT (improved) =================

@app.route("/manual_alert", methods=["POST"])
def manual_alert():
    if session.get("role") != "authority":
        return jsonify({"status": "unauthorized", "message": "Access denied"}), 403

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    alert_text = f"🚨 *MANUAL ALERT* 🚨\nCamera: CAM1\nTime: {timestamp}\nStatus: HIGH RISK (manual trigger)"

    # Log to CSV
    with open(LOG_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([timestamp, "CAM1", "MANUAL ALERT TRIGGERED - HIGH RISK"])

    # Send to Telegram
    success, result_msg = send_telegram(alert_text)

    if success:
        return jsonify({
            "status": "success",
            "message": "Alert logged and sent to Telegram"
        })
    else:
        return jsonify({
            "status": "partial",
            "message": f"Alert logged, but Telegram failed: {result_msg}"
        }), 200   # still 200 because log succeeded

# ================= OTHER ROUTES (unchanged except minor safety) =================

@app.route("/alerts")
def alerts_page():
    if session.get("role") != "authority":
        return redirect("/")
    return render_template("alerts.html")

@app.route("/logs")
def logs_page():
    if session.get("role") != "authority":
        return redirect("/")
    return render_template("logs.html")

@app.route("/settings", methods=["GET", "POST"])
def settings_page():
    if session.get("role") != "authority":
        return redirect("/")
    return render_template("settings.html", bot_token=BOT_TOKEN or "", chat_id=CHAT_ID or "")

@app.route("/api/alerts")
def api_alerts():
    data = []
    try:
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                data.append(row)
    except:
        pass
    return jsonify(data[::-1])

@app.route("/api/logs")
def api_logs():
    return api_alerts()

def generate(camera_id):
    while True:
        if camera_id in camera_frames:
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + camera_frames[camera_id] + b'\r\n')

@app.route("/video/<camera_id>")
def video(camera_id):
    return Response(generate(camera_id), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=5000)
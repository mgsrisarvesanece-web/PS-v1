# auto_alert_checker.py

import time
import threading
from camera_worker import camera_sri           # shared dict with current SRI values
from alert_manager import add_alert
from app import send_telegram, LOG_FILE        # reuse your existing functions

CHECK_INTERVAL = 15  # seconds

def auto_alert_loop():
    print("[AUTO ALERT] Background checker started — checking every {} seconds".format(CHECK_INTERVAL))

    while True:
        time.sleep(CHECK_INTERVAL)

        # Check all cameras
        for cam_id, current_sri in list(camera_sri.items()):
            # For now we use the same SRI for left/right (you can split later)
            should_send, alert_info = add_alert(cam_id, current_sri, current_sri)

            if should_send:
                level = alert_info["level"]
                timestamp = alert_info["timestamp"]
                sri = alert_info["sri_max"]
                action = alert_info["action"]

                message = f"""
🚨 AUTO ALERT — {level} CROWD DETECTED 🚨

📍 Camera: {cam_id}
🕒 Time: {timestamp}
🔢 Max SRI: {sri}
⚡ Action recommended: {action}
                """.strip()

                print(f"[AUTO ALERT] Sending Telegram for {cam_id} — {level}")
                
                # Send Telegram
                send_telegram(message)

                # Also log to your CSV (same as manual)
                import csv
                with open(LOG_FILE, "a", newline="", encoding="utf-8") as f:
                    writer = csv.writer(f)
                    writer.writerow([timestamp, cam_id, f"AUTO {level} ALERT - SRI {sri}"])

# Start the checker automatically when this file is imported
thread = threading.Thread(target=auto_alert_loop, daemon=True)
thread.start()
print("[AUTO ALERT] Checker thread launched")
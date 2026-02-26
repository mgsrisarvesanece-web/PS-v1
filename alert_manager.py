from datetime import datetime

MAX_ALERTS = 50
alerts = []                     # list of recent alerts (for display)

# Track last sent level per camera to avoid spamming the same alert
last_sent_level = {}            # camera_id → last level we notified about

def classify_level(sri):
    if sri < 0.30:
        return "SAFE"
    elif sri < 0.55:
        return "CAUTION"
    elif sri < 0.75:
        return "HIGH"
    else:
        return "CRITICAL"

def recommended_action(level):
    actions = {
        "SAFE": "No action required",
        "CAUTION": "Monitor situation",
        "HIGH": "Deploy staff to regulate crowd",
        "CRITICAL": "Initiate emergency crowd control protocol"
    }
    return actions.get(level, "Monitor")

def add_alert(camera_id, sri_left, sri_right):
    max_sri = max(sri_left, sri_right)
    level = classify_level(max_sri)

    alert = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "camera": camera_id,
        "level": level,
        "sri_max": round(max_sri, 2),
        "action": recommended_action(level)
    }

    alerts.append(alert)
    if len(alerts) > MAX_ALERTS:
        alerts.pop(0)

    # Decide if we should send Telegram now
    prev_level = last_sent_level.get(camera_id, "SAFE")
    should_send = (level in ["HIGH", "CRITICAL"]) and (level != prev_level)

    if should_send:
        last_sent_level[camera_id] = level

    return should_send, alert
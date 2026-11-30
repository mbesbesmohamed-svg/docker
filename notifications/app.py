import json
import os
from datetime import datetime, timezone
from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app)
DATA_FILE = os.getenv("DATA_FILE", "/data/notifications.json")

def charger_notifications():
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump([], f)
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def sauvegarder_notifications(data):
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

@app.get("/health")
def health():
    return jsonify({"service": "notifications", "status": "ok"}), 200

@app.get("/notifications")
def list_notifications():
    return jsonify(charger_notifications()), 200

@app.post("/notify")
def send_notification():
    body = request.get_json(silent=True) or {}
    if not body.get("message"):
        return jsonify({"erreur": "Le champ message est requis"}), 400

    notifications = charger_notifications()
    notif = {
        "id": len(notifications) + 1,
        "destinataire": body.get("destinataire", "Equipe PME"),
        "canal": body.get("canal", "email"),
        "message": body["message"],
        "date_envoi": datetime.now(timezone.utc).isoformat(),
    }
    notifications.append(notif)
    sauvegarder_notifications(notifications)
    return jsonify(notif), 201

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5003)


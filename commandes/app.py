import json
import os
from datetime import datetime, timezone
from flask import Flask, jsonify, request
from flask_cors import CORS
import requests

app = Flask(__name__)
CORS(app)
DATA_FILE = os.getenv("DATA_FILE", "/data/orders.json")
CATALOGUE_URL = os.getenv("CATALOGUE_URL", "http://catalogue:5001")
NOTIFICATIONS_URL = os.getenv("NOTIFICATIONS_URL", "http://notifications:5003")

def charger_commandes():
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump([], f)
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def sauvegarder_commandes(data):
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

@app.get("/health")
def health():
    return jsonify({"service": "commandes", "status": "ok"}), 200

@app.get("/orders")
def get_orders():
    return jsonify(charger_commandes()), 200

@app.post("/orders")
def create_order():
    body = request.get_json(silent=True) or {}
    product_id = body.get("product_id")
    quantite = int(body.get("quantite", 1))
    client = body.get("client", "Client Boutique")

    if not product_id or quantite <= 0:
        return jsonify({"erreur": "product_id et quantite (> 0) sont requis"}), 400

    try:
        resp_prod = requests.get(f"{CATALOGUE_URL}/products", params={"id": product_id}, timeout=5)
    except requests.RequestException as exc:
        return jsonify({"erreur": "Service catalogue indisponible", "detail": str(exc)}), 503

    if resp_prod.status_code != 200:
        return jsonify({"erreur": "Produit introuvable dans le catalogue"}), 404

    produit = resp_prod.json()
    montant_total = round(produit["prix_tnd"] * quantite, 2)

    commandes = charger_commandes()
    commande = {
        "id": len(commandes) + 1,
        "client": client,
        "product_id": produit["id"],
        "produit_nom": produit["nom"],
        "quantite": quantite,
        "montant_total_tnd": montant_total,
        "statut": "CONFIRMEE",
        "date_creation": datetime.now(timezone.utc).isoformat(),
    }
    commandes.append(commande)
    sauvegarder_commandes(commandes)

    notif_statut = "ENVOYEE"
    try:
        resp_notif = requests.post(
            f"{NOTIFICATIONS_URL}/notify",
            json={
                "destinataire": client,
                "canal": "email",
                "message": f"Commande #{commande['id']} confirmée pour {quantite}x {produit['nom']} ({montant_total} TND).",
            },
            timeout=5,
        )
        if resp_notif.status_code not in (200, 201):
            notif_statut = "ECHEC_NOTIFICATION"
    except requests.RequestException:
        notif_statut = "SERVICE_NOTIFICATION_INDISPONIBLE"

    return jsonify({"commande": commande, "notification": notif_statut}), 201

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5002)


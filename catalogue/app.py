import json
import os
from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app)
DATA_FILE = os.getenv("DATA_FILE", "/data/products.json")

PRODUITS_INITIAUX = [
    {"id": 1, "categorie": "Huiles essentielles", "nom": "Huile d'Argan Bio", "prix_tnd": 38.0, "stock": 25},
    {"id": 2, "categorie": "Savons", "nom": "Savon Artisanal Olivier & Romarin", "prix_tnd": 9.5, "stock": 40},
    {"id": 3, "categorie": "Cosmétiques naturels", "nom": "Baume Karité & Fleur d'Oranger", "prix_tnd": 24.0, "stock": 18},
]

def charger_produits():
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    if not os.path.exists(DATA_FILE):
        sauvegarder_produits(PRODUITS_INITIAUX)
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def sauvegarder_produits(data):
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

@app.get("/health")
def health():
    return jsonify({"service": "catalogue", "status": "ok"}), 200

@app.get("/products")
def get_products():
    produits = charger_produits()
    pid = request.args.get("id", type=int)
    if pid is not None:
        produit = next((p for p in produits if p["id"] == pid), None)
        if not produit:
            return jsonify({"erreur": "Produit introuvable"}), 404
        return jsonify(produit), 200
    return jsonify(produits), 200

@app.post("/products")
def add_product():
    body = request.get_json(silent=True) or {}
    if not body.get("nom") or "prix_tnd" not in body:
        return jsonify({"erreur": "Champs requis : nom, prix_tnd"}), 400
    produits = charger_produits()
    nouveau = {
        "id": max([p["id"] for p in produits], default=0) + 1,
        "categorie": body.get("categorie", "Cosmétiques naturels"),
        "nom": body["nom"],
        "prix_tnd": float(body["prix_tnd"]),
        "stock": int(body.get("stock", 10)),
    }
    produits.append(nouveau)
    sauvegarder_produits(produits)
    return jsonify(nouveau), 201

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)


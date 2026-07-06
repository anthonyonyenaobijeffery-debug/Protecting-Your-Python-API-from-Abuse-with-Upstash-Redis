"""
Flask API for a small "items" resource, protected by a Redis-backed
rate limiter.

Layering:
- app.py (this file) only handles HTTP: routing, request parsing,
  response shaping.
- rate_limiter.py owns the rate-limiting logic and is applied as a
  single decorator per route — routes don't need to know how it works.
- store.py owns item persistence and knows nothing about HTTP or Redis.
"""
from flask import Flask, request, jsonify

import store
from rate_limiter import rate_limit

app = Flask(__name__)


@app.route("/items", methods=["GET"])
@rate_limit
def list_items_route():
    return jsonify(store.list_items())


@app.route("/items/<int:item_id>", methods=["GET"])
@rate_limit
def get_item_route(item_id):
    item = store.get_item(item_id)
    if item is None:
        return jsonify({"error": "not_found", "message": "Item does not exist."}), 404
    return jsonify(item)


@app.route("/items", methods=["POST"])
@rate_limit
def create_item_route():
    data = request.get_json(silent=True) or {}
    name = data.get("name")
    if not name:
        return jsonify({"error": "bad_request", "message": "'name' is required."}), 400
    item = store.create_item(name=name, description=data.get("description", ""))
    return jsonify(item), 201


@app.route("/items/<int:item_id>", methods=["PUT"])
@rate_limit
def update_item_route(item_id):
    data = request.get_json(silent=True) or {}
    item = store.update_item(
        item_id,
        name=data.get("name"),
        description=data.get("description"),
    )
    if item is None:
        return jsonify({"error": "not_found", "message": "Item does not exist."}), 404
    return jsonify(item)


@app.route("/items/<int:item_id>", methods=["DELETE"])
@rate_limit
def delete_item_route(item_id):
    deleted = store.delete_item(item_id)
    if not deleted:
        return jsonify({"error": "not_found", "message": "Item does not exist."}), 404
    return "", 204


if __name__ == "__main__":
    app.run(debug=True, port=5000)

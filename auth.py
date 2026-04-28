from functools import wraps
from flask import session, jsonify

SELLERS = {
    "seller_1": "password1",
    "seller_2": "password2",
    "seller_3": "password3",
}

SELLER_IDS = {
    "seller_1": "S001",
    "seller_2": "S002",
    "seller_3": "S003",
}


def get_seller_id(username: str) -> str:
    """Return the seller ID for a given username."""
    return SELLER_IDS[username]


def check_credentials(username: str, password: str) -> bool:
    return SELLERS.get(username) == password


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            return jsonify({"error": "unauthorized"}), 401
        return f(*args, **kwargs)
    return decorated

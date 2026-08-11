from functools import wraps

from flask import jsonify
from flask_jwt_extended import get_jwt, jwt_required


def role_check(required_role):
    def decorator(function):
        @jwt_required()
        @wraps(function)
        def wrapper(*args, **kwargs):
            claims = get_jwt()

            if "role" not in claims or claims["role"] != required_role:
                return jsonify({"msg": "Missing Authorization Header"}), 401

            return function(*args, **kwargs)

        return wrapper

    return decorator
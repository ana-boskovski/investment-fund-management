from flask import Flask, request, jsonify

from configuration import Configuration
from models import database, User

from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity

import time
import re

app = Flask(__name__)
app.config.from_object(Configuration)

database.init_app(app)
jwt = JWTManager(app)

database_created = False

while not database_created:
    try:
        with app.app_context():
            database.create_all()

            director = User.query.filter(User.email == "onlymoney@gmail.com").first()

            if director is None:
                director = User(
                    forename="Scrooge",
                    surname="McDuck",
                    email="onlymoney@gmail.com",
                    password="evenmoremoney",
                    role="director"
                )

                database.session.add(director)
                database.session.commit()

            database_created = True

    except Exception:
        time.sleep(1)


def is_valid_email(email):
    if type(email) != str:
        return False

    if len(email) > 256:
        return False

    email_regex = r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$"

    return re.fullmatch(email_regex, email) is not None


@app.route('/register', methods=['POST'])
def register():
    data = request.json
    if data is None:
        data = {}

    if "forename" not in data or data["forename"]=="":
        return jsonify({"message":"Field forename is missing."}), 400
    if "surname" not in data or data["surname"]=="":
        return jsonify({"message":"Field surname is missing."}), 400
    if "email" not in data or data["email"]=="":
        return jsonify({"message":"Field email is missing."}), 400
    if "password" not in data or data["password"]=="":
        return jsonify({"message":"Field password is missing."}), 400

    forename = data["forename"]
    surname = data["surname"]
    email = data["email"]
    password = data["password"]

    if is_valid_email(email) == False:
        return jsonify({"message": "Invalid email."}), 400
    if type(password) != str or len(password) > 256 or len(password) < 8:
        return jsonify({"message": "Invalid password."}), 400

    user = User.query.filter(User.email == email).first()

    if user is not None:
        return jsonify({"message": "Email already exists."}), 400

    new_user = User(
        forename=forename,
        surname=surname,
        email=email,
        password=password,
        role="employee"
    )

    database.session.add(new_user)
    database.session.commit()

    return "", 200

@app.route('/login', methods=['POST'])
def login():
    data = request.json
    if data is None:
        data = {}

    if "email" not in data or data["email"]=="":
        return jsonify({"message":"Field email is missing."}), 400
    if "password" not in data or data["password"]=="":
        return jsonify({"message":"Field password is missing."}), 400

    email = data["email"]
    password = data["password"]

    if is_valid_email(email) == False:
        return jsonify({"message": "Invalid email."}), 400
    if type(password) != str or len(password) > 256:
        return jsonify({"message": "Invalid credentials."}), 400

    user = User.query.filter(User.email == email, User.password == password).first()

    if user is None:
        return jsonify({"message": "Invalid credentials."}), 400

    claims = {
        "forename": user.forename,
        "surname": user.surname,
        "email": user.email,
        "role": user.role
    }

    access_token = create_access_token(
        identity=user.email,
        additional_claims=claims
    )

    return jsonify({"accessToken": access_token}), 200


@app.route('/delete', methods=['POST'])
@jwt_required()
def delete():
    email = get_jwt_identity()

    user = User.query.filter(User.email == email).first()

    if user is None:
        return jsonify({"message": "Unknown user."}), 400

    database.session.delete(user)
    database.session.commit()

    return "", 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)




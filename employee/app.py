from flask import Flask, jsonify, request
from flask_jwt_extended import JWTManager

from configuration import Configuration
from decorators import role_check

import re

from pymongo import MongoClient
from bson import ObjectId

import redis
import json
from uuid import uuid4

import time

app = Flask(__name__)
app.config.from_object(Configuration)
jwt = JWTManager(app)

mongo_client = MongoClient(
    host=Configuration.MONGO_HOST,
    port=Configuration.MONGO_PORT,
    username=Configuration.MONGO_USERNAME,
    password=Configuration.MONGO_PASSWORD,
    authSource=Configuration.MONGO_AUTH_SOURCE,
    serverSelectionTimeoutMS=1000
)

mongo_database = mongo_client[Configuration.MONGO_DATABASE]
assets_collection = mongo_database["assets"]

redis_client = redis.Redis(
    host=Configuration.REDIS_HOST,
    port=Configuration.REDIS_PORT,
    decode_responses=True
)

services_ready = False

while not services_ready:
    try:
        mongo_client.admin.command("ping")
        redis_client.ping()
        services_ready = True

    except Exception as error:
        print("Waiting for MongoDB/Redis:", error)
        time.sleep(1)

def asset_to_json(asset):
    result = {
        "id": str(asset["_id"]),
        "name": asset["name"],
        "categories": asset["categories"],
        "buying_date": asset["buying_date"],
        "buying_price": asset["buying_price"],
        "info": asset["info"]
    }

    if "selling_date" in asset:
        result["selling_date"] = asset["selling_date"]

    if "selling_price" in asset:
        result["selling_price"] = asset["selling_price"]

    return result


def parse_object_id(value):
    try:
        return ObjectId(value)
    except Exception:
        return None

@app.route("/search", methods=["POST"])
@role_check("employee")
def search():
    data = request.json

    if data is None:
        data = {}

    filters = {}

    if "name" in data and data["name"] != "":
        filters["name"] = {"$regex": re.escape(data["name"])}

    if "category" in data and data["category"] != "":
        filters["categories"] = data["category"]

    if "buying_date" in data and data["buying_date"] != "":
        buying_date = data["buying_date"]

        filters["buying_date"] = {"$gt": buying_date}

    if "selling_date" in data and data["selling_date"] != "":
        selling_date = data["selling_date"]

        filters["selling_date"] = {"$lt": selling_date}

    if "info_filters" in data and data["info_filters"] != []:
        for info_filter in data["info_filters"]:
            field = "info." + info_filter["field"]
            operator = "$" + info_filter["operator"]
            value = info_filter["value"]

            if field not in filters:
                filters[field] = {}

            filters[field][operator] = value

    assets = list(assets_collection.find(filters))

    return jsonify({"assets": [asset_to_json(asset) for asset in assets]}), 200

@app.route("/create_buy_order", methods=["POST"])
@role_check("employee")
def create_buy_order():
    data = request.json

    if data is None:
        data = {}

    if "name" not in data or data["name"] == "":
        return jsonify({"message": "Field name is missing."}), 400

    if "categories" not in data or data["categories"] == "":
        return jsonify({"message": "Field categories is missing."}), 400

    if "buying_price" not in data or data["buying_price"] == "":
        return jsonify({"message": "Field buying_price is missing."}), 400

    if "info" not in data or data["info"] == "":
        return jsonify({"message": "Field info is missing."}), 400

    name = data["name"]
    categories = data["categories"]
    buying_price = data["buying_price"]
    info = data["info"]

    if categories == []:
        return jsonify({"message": "Categories list is empty."}), 400

    if type(buying_price) != int and type(buying_price) != float:
        return jsonify({"message": "Invalid buying price."}), 400

    if buying_price <= 0:
        return jsonify({"message": "Invalid buying price."}), 400

    order_uuid = str(uuid4())

    order = {
        "uuid": order_uuid,
        "order_type": "BUY",
        "name": name,
        "categories": categories,
        "buying_price": buying_price,
        "info": info
    }

    key = Configuration.REDIS_ORDERS_PREFIX + ":" + order_uuid

    redis_client.set(key, json.dumps(order))

    return "", 200


@app.route("/create_sell_order", methods=["POST"])
@role_check("employee")
def create_sell_order():
    data = request.json

    if data is None:
        data = {}

    if "id" not in data or data["id"] == "":
        return jsonify({"message": "Field id is missing."}), 400

    if "selling_price" not in data or data["selling_price"] == "":
        return jsonify({"message": "Field selling_price is missing."}), 400

    id = data["id"]
    selling_price = data["selling_price"]

    object_id = parse_object_id(id)

    if object_id is None:
        return jsonify({"message": "Invalid id."}), 400

    asset = assets_collection.find_one({"_id": object_id})

    if asset is None:
        return jsonify({"message": "Invalid id."}), 400

    if type(selling_price) != int and type(selling_price) != float:
        return jsonify({"message": "Invalid selling price."}), 400

    if selling_price <= 0:
        return jsonify({"message": "Invalid selling price."}), 400

    order_uuid = str(uuid4())

    order = {
        "uuid": order_uuid,
        "order_type": "SELL",
        "id": id,
        "selling_price": selling_price
    }

    key = Configuration.REDIS_ORDERS_PREFIX + ":" + order_uuid

    redis_client.set(key, json.dumps(order))

    return "", 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
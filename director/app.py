from flask import Flask, request, jsonify
from uuid import UUID
from flask_jwt_extended import JWTManager

from configuration import Configuration
from decorators import role_check

from pymongo import MongoClient

import json
from redis import Redis

from datetime import datetime, timezone
from bson import ObjectId

import threading
import time
from web3 import Web3, HTTPProvider

CACHE_TEST_MARKER = "CACHE_TEST_2"

web3 = None

if Configuration.BLOCKCHAIN_ENABLED:
    web3 = Web3(HTTPProvider(Configuration.PROVIDER_URL))

voting_contracts = {}

VOTING_CONTRACT_ABI = json.loads(r'''[{"inputs": [{"internalType": "address[]", "name": "voters", "type": "address[]"}], "stateMutability": "nonpayable", "type": "constructor"}, {"anonymous": false, "inputs": [{"indexed": true, "internalType": "address", "name": "voter", "type": "address"}, {"indexed": false, "internalType": "bool", "name": "approved", "type": "bool"}], "name": "Vote", "type": "event"}, {"inputs": [{"internalType": "address", "name": "", "type": "address"}], "name": "allowedVoters", "outputs": [{"internalType": "bool", "name": "", "type": "bool"}], "stateMutability": "view", "type": "function"}, {"inputs": [], "name": "approvals", "outputs": [{"internalType": "uint256", "name": "", "type": "uint256"}], "stateMutability": "view", "type": "function"}, {"inputs": [], "name": "approve", "outputs": [], "stateMutability": "nonpayable", "type": "function"}, {"inputs": [], "name": "finished", "outputs": [{"internalType": "bool", "name": "", "type": "bool"}], "stateMutability": "view", "type": "function"}, {"inputs": [], "name": "getResult", "outputs": [{"internalType": "bool", "name": "decided", "type": "bool"}, {"internalType": "bool", "name": "approved", "type": "bool"}], "stateMutability": "view", "type": "function"}, {"inputs": [], "name": "majority", "outputs": [{"internalType": "uint256", "name": "", "type": "uint256"}], "stateMutability": "view", "type": "function"}, {"inputs": [], "name": "reject", "outputs": [], "stateMutability": "nonpayable", "type": "function"}, {"inputs": [], "name": "rejections", "outputs": [{"internalType": "uint256", "name": "", "type": "uint256"}], "stateMutability": "view", "type": "function"}, {"inputs": [{"internalType": "address", "name": "", "type": "address"}], "name": "voted", "outputs": [{"internalType": "bool", "name": "", "type": "bool"}], "stateMutability": "view", "type": "function"}]''')

VOTING_CONTRACT_BYTECODE = "0x60806040523480156200001157600080fd5b506040516200120f3803806200120f8339818101604052810190620000379190620004bf565b60008151116200007e576040517f08c379a0000000000000000000000000000000000000000000000000000000008152600401620000759062000571565b60405180910390fd5b600160028251620000909190620005cc565b14620000d3576040517f08c379a0000000000000000000000000000000000000000000000000000000008152600401620000ca9062000654565b60405180910390fd5b600160028251620000e59190620006a5565b620000f19190620006dd565b60048190555060005b8151811015620002c957600073ffffffffffffffffffffffffffffffffffffffff1682828151811062000132576200013162000718565b5b602002602001015173ffffffffffffffffffffffffffffffffffffffff160362000193576040517f08c379a00000000000000000000000000000000000000000000000000000000081526004016200018a9062000797565b60405180910390fd5b600080838381518110620001ac57620001ab62000718565b5b602002602001015173ffffffffffffffffffffffffffffffffffffffff1673ffffffffffffffffffffffffffffffffffffffff16815260200190815260200160002060009054906101000a900460ff16156200023f576040517f08c379a0000000000000000000000000000000000000000000000000000000008152600401620002369062000797565b60405180910390fd5b60016000808484815181106200025a576200025962000718565b5b602002602001015173ffffffffffffffffffffffffffffffffffffffff1673ffffffffffffffffffffffffffffffffffffffff16815260200190815260200160002060006101000a81548160ff0219169083151502179055508080620002c090620007b9565b915050620000fa565b505062000806565b6000604051905090565b600080fd5b600080fd5b600080fd5b6000601f19601f8301169050919050565b7f4e487b7100000000000000000000000000000000000000000000000000000000600052604160045260246000fd5b6200033582620002ea565b810181811067ffffffffffffffff82111715620003575762000356620002fb565b5b80604052505050565b60006200036c620002d1565b90506200037a82826200032a565b919050565b600067ffffffffffffffff8211156200039d576200039c620002fb565b5b602082029050602081019050919050565b600080fd5b600073ffffffffffffffffffffffffffffffffffffffff82169050919050565b6000620003e082620003b3565b9050919050565b620003f281620003d3565b8114620003fe57600080fd5b50565b6000815190506200041281620003e7565b92915050565b60006200042f62000429846200037f565b62000360565b90508083825260208201905060208402830185811115620004555762000454620003ae565b5b835b818110156200048257806200046d888262000401565b84526020840193505060208101905062000457565b5050509392505050565b600082601f830112620004a457620004a3620002e5565b5b8151620004b684826020860162000418565b91505092915050565b600060208284031215620004d857620004d7620002db565b5b600082015167ffffffffffffffff811115620004f957620004f8620002e0565b5b62000507848285016200048c565b91505092915050565b600082825260208201905092915050565b7f566f746572732072657175697265642e00000000000000000000000000000000600082015250565b60006200055960108362000510565b9150620005668262000521565b602082019050919050565b600060208201905081810360008301526200058c816200054a565b9050919050565b6000819050919050565b7f4e487b7100000000000000000000000000000000000000000000000000000000600052601260045260246000fd5b6000620005d98262000593565b9150620005e68362000593565b925082620005f957620005f86200059d565b5b828206905092915050565b7f4f6464206e756d626572206f6620766f746572732072657175697265642e0000600082015250565b60006200063c601e8362000510565b9150620006498262000604565b602082019050919050565b600060208201905081810360008301526200066f816200062d565b9050919050565b7f4e487b7100000000000000000000000000000000000000000000000000000000600052601160045260246000fd5b6000620006b28262000593565b9150620006bf8362000593565b925082620006d257620006d16200059d565b5b828204905092915050565b6000620006ea8262000593565b9150620006f78362000593565b925082820190508082111562000712576200071162000676565b5b92915050565b7f4e487b7100000000000000000000000000000000000000000000000000000000600052603260045260246000fd5b7f496e76616c696420616464726573732e00000000000000000000000000000000600082015250565b60006200077f60108362000510565b91506200078c8262000747565b602082019050919050565b60006020820190508181036000830152620007b28162000770565b9050919050565b6000620007c68262000593565b91507fffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff8203620007fb57620007fa62000676565b5b600182019050919050565b6109f980620008166000396000f3fe608060405234801561001057600080fd5b50600436106100935760003560e01c8063aec2ccae11610066578063aec2ccae146100fa578063b05dba961461012a578063b6e54bdf14610148578063bef4876b14610166578063de2927891461018457610093565b806312424e3f14610098578063255adfd4146100a25780634dc415de146100d25780635988ae2c146100dc575b600080fd5b6100a06101a3565b005b6100bc60048036038101906100b7919061074b565b6103f4565b6040516100c99190610793565b60405180910390f35b6100da610414565b005b6100e4610665565b6040516100f191906107c7565b60405180910390f35b610114600480360381019061010f919061074b565b61066b565b6040516101219190610793565b60405180910390f35b61013261068b565b60405161013f91906107c7565b60405180910390f35b610150610691565b60405161015d91906107c7565b60405180910390f35b61016e610697565b60405161017b9190610793565b60405180910390f35b61018c6106aa565b60405161019a9291906107e2565b60405180910390f35b600560009054906101000a900460ff16156101f3576040517f08c379a00000000000000000000000000000000000000000000000000000000081526004016101ea90610868565b60405180910390fd5b6000803373ffffffffffffffffffffffffffffffffffffffff1673ffffffffffffffffffffffffffffffffffffffff16815260200190815260200160002060009054906101000a900460ff1661027e576040517f08c379a0000000000000000000000000000000000000000000000000000000008152600401610275906108d4565b60405180910390fd5b600160003373ffffffffffffffffffffffffffffffffffffffff1673ffffffffffffffffffffffffffffffffffffffff16815260200190815260200160002060009054906101000a900460ff161561030b576040517f08c379a000000000000000000000000000000000000000000000000000000000815260040161030290610940565b60405180910390fd5b60018060003373ffffffffffffffffffffffffffffffffffffffff1673ffffffffffffffffffffffffffffffffffffffff16815260200190815260200160002060006101000a81548160ff021916908315150217905550600160026000828254610375919061098f565b92505081905550600454600254106103a3576001600560006101000a81548160ff0219169083151502179055505b3373ffffffffffffffffffffffffffffffffffffffff167fa635d31e67484fd1d93ba01ab0ef882e4440a78aa40d0e2771e8a2aace45986960016040516103ea9190610793565b60405180910390a2565b60006020528060005260406000206000915054906101000a900460ff1681565b600560009054906101000a900460ff1615610464576040517f08c379a000000000000000000000000000000000000000000000000000000000815260040161045b90610868565b60405180910390fd5b6000803373ffffffffffffffffffffffffffffffffffffffff1673ffffffffffffffffffffffffffffffffffffffff16815260200190815260200160002060009054906101000a900460ff166104ef576040517f08c379a00000000000000000000000000000000000000000000000000000000081526004016104e6906108d4565b60405180910390fd5b600160003373ffffffffffffffffffffffffffffffffffffffff1673ffffffffffffffffffffffffffffffffffffffff16815260200190815260200160002060009054906101000a900460ff161561057c576040517f08c379a000000000000000000000000000000000000000000000000000000000815260040161057390610940565b60405180910390fd5b60018060003373ffffffffffffffffffffffffffffffffffffffff1673ffffffffffffffffffffffffffffffffffffffff16815260200190815260200160002060006101000a81548160ff0219169083151502179055506001600360008282546105e6919061098f565b9250508190555060045460035410610614576001600560006101000a81548160ff0219169083151502179055505b3373ffffffffffffffffffffffffffffffffffffffff167fa635d31e67484fd1d93ba01ab0ef882e4440a78aa40d0e2771e8a2aace459869600060405161065b9190610793565b60405180910390a2565b60035481565b60016020528060005260406000206000915054906101000a900460ff1681565b60025481565b60045481565b600560009054906101000a900460ff1681565b600080600454600254106106c457600180915091506106e4565b600454600354106106dc5760016000915091506106e4565b600080915091505b9091565b600080fd5b600073ffffffffffffffffffffffffffffffffffffffff82169050919050565b6000610718826106ed565b9050919050565b6107288161070d565b811461073357600080fd5b50565b6000813590506107458161071f565b92915050565b600060208284031215610761576107606106e8565b5b600061076f84828501610736565b91505092915050565b60008115159050919050565b61078d81610778565b82525050565b60006020820190506107a86000830184610784565b92915050565b6000819050919050565b6107c1816107ae565b82525050565b60006020820190506107dc60008301846107b8565b92915050565b60006040820190506107f76000830185610784565b6108046020830184610784565b9392505050565b600082825260208201905092915050565b7f566f74696e6720656e6465642e00000000000000000000000000000000000000600082015250565b6000610852600d8361080b565b915061085d8261081c565b602082019050919050565b6000602082019050818103600083015261088181610845565b9050919050565b7f496e76616c696420616464726573732e00000000000000000000000000000000600082015250565b60006108be60108361080b565b91506108c982610888565b602082019050919050565b600060208201905081810360008301526108ed816108b1565b9050919050565b7f416c726561647920766f7465642e000000000000000000000000000000000000600082015250565b600061092a600e8361080b565b9150610935826108f4565b602082019050919050565b600060208201905081810360008301526109598161091d565b9050919050565b7f4e487b7100000000000000000000000000000000000000000000000000000000600052601160045260246000fd5b600061099a826107ae565b91506109a5836107ae565b92508282019050808211156109bd576109bc610960565b5b9291505056fea26469706673582212209a72f7104ec525ab7107247a15a61aaf746accdce0d9c641f1f87d9a8ad7eaec64736f6c63430008120033"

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

redis_client = Redis(
    host=Configuration.REDIS_HOST,
    port=Configuration.REDIS_PORT,
    db=0,
    decode_responses=True
)

services_ready = False

while not services_ready:
    try:
        mongo_client.admin.command("ping")
        redis_client.ping()

        if Configuration.BLOCKCHAIN_ENABLED and web3.is_connected() == False:
            raise Exception("Ganache is not ready.")

        services_ready = True

    except Exception as error:
        print("Waiting for MongoDB/Redis/Ganache:", error)
        time.sleep(1)

def valid_uuid(value):
    if type(value) != str:
        return False

    try:
        UUID(value)
        return True
    except ValueError:
        return False

def valid_address(value):
    if type(value) != str:
        return False

    if web3 is None:
        return False

    return web3.is_address(value)

def parse_object_id(value):
    try:
        return ObjectId(value)
    except Exception:
        return None


def current_iso_datetime():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")

def apply_decision(order_uuid, approved):
    key = Configuration.REDIS_ORDERS_PREFIX + ":" + order_uuid
    value = redis_client.get(key)

    if value is None:
        return

    order = json.loads(value)

    if approved:
        current_time = current_iso_datetime()

        if order["order_type"] == "BUY":
            asset = {
                "name": order["name"],
                "categories": order["categories"],
                "buying_date": current_time,
                "buying_price": order["buying_price"],
                "info": order["info"]
            }

            assets_collection.insert_one(asset)

        elif order["order_type"] == "SELL":
            object_id = parse_object_id(order["id"])

            assets_collection.update_one({"_id": object_id},{
                "$set": {
                    "selling_date": current_time,
                    "selling_price": order["selling_price"]
                }
            }
        )

    redis_client.delete(key)


def deploy_voting_contract(voters):
    contract = web3.eth.contract(
        abi=VOTING_CONTRACT_ABI,
        bytecode=VOTING_CONTRACT_BYTECODE
    )

    transaction = contract.constructor(voters).build_transaction({
        "from": web3.eth.accounts[0],
        "nonce": web3.eth.get_transaction_count(web3.eth.accounts[0]),
        "gas": 3000000,
        "gasPrice": 1
    })

    transaction_hash = web3.eth.send_transaction(transaction)
    receipt = web3.eth.wait_for_transaction_receipt(transaction_hash)

    return receipt.contractAddress


def monitor_votes():
    while True:
        try:
            if Configuration.BLOCKCHAIN_ENABLED:
                contract_addresses = list(voting_contracts.keys())

                for contract_address_key in contract_addresses:
                    voting = voting_contracts.get(contract_address_key)

                    if voting is None:
                        continue

                    contract_address = voting["contract_address"]

                    contract = web3.eth.contract(
                        address=contract_address,
                        abi=VOTING_CONTRACT_ABI
                    )

                    result = contract.functions.getResult().call()

                    decided = result[0]
                    approved = result[1]

                    if decided:
                        apply_decision(voting["uuid"], approved)
                        del voting_contracts[contract_address_key]


        except Exception as error:
            print("Error while monitoring votes:", error, flush=True)

        time.sleep(1)


@app.route("/pending_orders", methods=["GET"])
@role_check("director")
def pending_orders():
    keys = redis_client.keys(Configuration.REDIS_ORDERS_PREFIX + ":*")

    orders = []

    for key in keys:
        value = redis_client.get(key)

        if value is not None:
            order = json.loads(value)
            orders.append(order)

    return jsonify({"orders": orders}), 200


@app.route("/decision", methods=["POST"])
@role_check("director")
def decision():
    data = request.json

    if data is None:
        data = {}

    if "uuid" not in data or data["uuid"] == "":
        return jsonify({"message": "Field uuid is missing."}), 400

    order_uuid = data["uuid"]

    if not valid_uuid(order_uuid):
        return jsonify({"message": "Invalid uuid."}), 400

    key = Configuration.REDIS_ORDERS_PREFIX + ":" + order_uuid
    value = redis_client.get(key)

    if value is None:
        return jsonify({"message": "Invalid uuid."}), 400

    if not Configuration.BLOCKCHAIN_ENABLED:
        if "approved" not in data:
            return jsonify({"message": "Field approved is missing."}), 400

        approved = data["approved"]

        if type(approved) != bool:
            return jsonify({"message": "Invalid decision."}), 400

        apply_decision(order_uuid, approved)

        return "", 200

    if "voters" not in data or data["voters"] == []:
        return jsonify({"message": "Field voters is missing."}), 400

    voters = data["voters"]

    normalized_voters = []
    seen_voters = set()

    for voter in voters:
        if not valid_address(voter):
            return jsonify({"message": "Invalid voter address."}), 400

        checksum_voter = web3.to_checksum_address(voter)

        if checksum_voter.lower() in seen_voters:
            return jsonify({"message": "Invalid voter address."}), 400

        seen_voters.add(checksum_voter.lower())
        normalized_voters.append(checksum_voter)

    voters = normalized_voters

    if len(voters) % 2 == 0:
        return jsonify({"message": "Even number of voters."}), 400

    contract_address = deploy_voting_contract(voters)

    voting_contracts[contract_address.lower()] = {
        "uuid": order_uuid,
        "contract_address": contract_address
    }

    contract = web3.eth.contract(
        address=contract_address,
        abi=VOTING_CONTRACT_ABI
    )

    approve_data = contract.functions.approve()._encode_transaction_data()
    reject_data = contract.functions.reject()._encode_transaction_data()

    return jsonify({
        "approve_transaction": {
            "to": contract_address,
            "data": approve_data
        },
        "reject_transaction": {
            "to": contract_address,
            "data": reject_data
        }
    }), 200


@app.route("/report", methods=["GET"])
@role_check("director")
def report():
    pipeline = [
        {
            "$unwind": "$categories"
        },
        {
            "$group": {
                "_id": "$categories",
                "spent": {
                    "$sum": "$buying_price"
                },
                "earned": {
                    "$sum": {
                        "$cond": [
                            {
                                "$and": [
                                    {"$ne": ["$selling_price", None]},
                                    {"$ne": ["$selling_date", None]}
                                ]
                            },
                            "$selling_price",
                            0
                        ]
                    }
                }
            }
        },
        {
            "$project": {
                "_id": 0,
                "category": "$_id",
                "spent": 1,
                "earned": 1
            }
        },
        {
            "$sort": {
                "earned": -1,
                "spent": 1,
                "category": 1
            }
        }
    ]

    statistics = list(assets_collection.aggregate(pipeline))

    return jsonify({"statistics": statistics}), 200


if Configuration.BLOCKCHAIN_ENABLED:
    blockchain_thread = threading.Thread(target=monitor_votes, daemon=True)
    blockchain_thread.start()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True, use_reloader=False)
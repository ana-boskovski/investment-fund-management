import json
import solcx

SOLC_VERSION = "0.8.18"
CONTRACT_PATH = "solidity/OrderVoting.sol"

solcx.install_solc(SOLC_VERSION)

with open(CONTRACT_PATH, "r") as file:
    source = file.read()

result = solcx.compile_source(
    source,
    output_values=["abi", "bin"],
    solc_version=SOLC_VERSION
)

contract_key = list(result.keys())[0]
abi = result[contract_key]["abi"]
bytecode = result[contract_key]["bin"]

with open("solidity/OrderVoting.abi", "w") as file:
    json.dump(abi, file)

with open("solidity/OrderVoting.bin", "w") as file:
    file.write(bytecode)

print("ABI and bytecode generated.")
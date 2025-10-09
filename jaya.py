import hashlib
import json
from time import time
from flask import Flask, jsonify, request, render_template_string
from datetime import datetime

# --------------------------
# Blockchain Classes
# --------------------------
class Block:
    def __init__(self, index, transactions, timestamp, previous_hash, proof):
        self.index = index
        self.transactions = transactions
        self.timestamp = timestamp
        self.previous_hash = previous_hash
        self.proof = proof

    def compute_hash(self):
        block_string = json.dumps(self.__dict__, sort_keys=True)
        return hashlib.sha256(block_string.encode()).hexdigest()


class Blockchain:
    def __init__(self):
        self.chain = []
        self.pending_transactions = []
        self.create_block(proof=0, previous_hash="0")  # Genesis block

    def create_block(self, proof, previous_hash):
        block_transactions = self.pending_transactions.copy()
        block = Block(
            index=len(self.chain) + 1,
            transactions=block_transactions,
            timestamp=time(),
            previous_hash=previous_hash,
            proof=proof
        )
        self.pending_transactions = []
        self.chain.append(block)
        return block

    def add_transaction(self, voter_id, candidate, location):
        self.pending_transactions.append({
            'voter_id': voter_id,
            'candidate': candidate,
            'location': location,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        })
        return self.last_block.index + 1

    @property
    def last_block(self):
        return self.chain[-1]

    def proof_of_work(self, last_proof):
        proof = 0
        while not self.valid_proof(last_proof, proof):
            proof += 1
        return proof

    @staticmethod
    def valid_proof(last_proof, proof):
        guess = f"{last_proof}{proof}".encode()
        guess_hash = hashlib.sha256(guess).hexdigest()
        return guess_hash[:4] == "0000"


# --------------------------
# Flask App
# --------------------------
app = Flask(__name__)
blockchain = Blockchain()

# Single-page HTML template
HTML_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>VoteChain – Blockchain Voting System</title>
<style>
body { font-family: Arial, sans-serif; margin: 20px; background:#f8f9fa; }
h1 { color: #2c3e50; text-align:center; }
table { border-collapse: collapse; width: 100%; margin-top: 10px;}
th, td { border: 1px solid #ddd; padding: 8px; text-align: left;}
th { background-color: #e9ecef; }
button { padding: 10px 20px; margin-top: 10px; cursor: pointer; background:#007bff;color:white;border:none;border-radius:5px;}
button:hover { background:#0056b3;}
form { margin-top: 20px; text-align:center; }
input { padding: 5px; margin: 5px;}
.last-block { border: 2px solid #dc3545; padding: 10px; margin-bottom: 10px; border-radius:5px; background:#fff; }
.stats { margin-top: 20px; font-weight: bold; text-align:center; }
.card { background:#fff; border-radius:5px; padding:10px; margin-bottom:15px; box-shadow:0 2px 5px rgba(0,0,0,0.1);}
</style>
</head>
<body>
<h1>VoteChain – Blockchain Voting System</h1>

<div class="stats" id="statsDiv"></div>

<h2>Add Vote</h2>
<form id="voteForm">
  Voter ID: <input type="text" id="voter_id" required>
  Candidate: <input type="text" id="candidate" required>
  Location: <input type="text" id="location" required>
  <button type="submit">Submit Vote</button>
</form>

<h2>Mine Block</h2>
<div style="text-align:center;">
<button onclick="mineBlock()">⛏ Mine Block</button>
<button onclick="clearPending()">🗑 Clear Pending Votes</button>
</div>

<h2>Blockchain</h2>
<div id="blockchainDiv"></div>

<script>
// Add vote via POST
document.getElementById("voteForm").addEventListener("submit", function(e) {
    e.preventDefault();
    const voter_id = document.getElementById("voter_id").value;
    const candidate = document.getElementById("candidate").value;
    const location = document.getElementById("location").value;

    fetch("/transactions/new", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({voter_id, candidate, location})
    })
    .then(response => response.json())
    .then(data => {
        alert(data.message);
        document.getElementById("voteForm").reset();
        loadBlockchain();
        loadStats();
    });
});

// Mine block via GET
function mineBlock() {
    fetch("/mine")
    .then(response => response.json())
    .then(data => {
        alert(data.message);
        loadBlockchain();
        loadStats();
    });
}

// Clear pending votes
function clearPending() {
    fetch("/transactions/clear", {method:"POST"})
    .then(()=> {
        loadBlockchain();
        loadStats();
    });
}

// Load blockchain and display
function loadBlockchain() {
    fetch("/chain")
    .then(response => response.json())
    .then(data => {
        const chainDiv = document.getElementById("blockchainDiv");
        chainDiv.innerHTML = "";
        data.chain.forEach(block => {
            let blockClass = (block.index === data.chain.length) ? "last-block" : "card";
            let blockHTML = `<div class="${blockClass}"><table><tr><th colspan='4'>Block ${block.index}</th></tr>`;
            blockHTML += `<tr><td colspan='4'><strong>Previous Hash:</strong> ${block.previous_hash}</td></tr>`;
            blockHTML += `<tr><td colspan='4'><strong>Proof:</strong> ${block.proof}</td></tr>`;
            blockHTML += `<tr><td colspan='4'><strong>Timestamp:</strong> ${new Date(block.timestamp*1000).toLocaleString()}</td></tr>`;
            blockHTML += "<tr><th>Voter ID</th><th>Candidate</th><th>Location</th><th>Timestamp</th></tr>";

            if(block.transactions.length > 0){
                block.transactions.forEach(tx => {
                    if(tx.voter_id==="0"){
                        blockHTML += `<tr style="color:green;font-weight:bold;"><td>Miner Reward</td><td>${tx.candidate}</td><td>${tx.location}</td><td>${tx.timestamp}</td></tr>`;
                    } else {
                        blockHTML += `<tr><td>${tx.voter_id}</td><td>${tx.candidate}</td><td>${tx.location}</td><td>${tx.timestamp}</td></tr>`;
                    }
                });
            } else {
                blockHTML += "<tr><td colspan='4'>No votes</td></tr>";
            }
            blockHTML += "</table></div><br>";
            chainDiv.innerHTML += blockHTML;
        });
    });
}

// Load stats
function loadStats(){
    fetch("/stats")
    .then(response => response.json())
    .then(data => {
        document.getElementById("statsDiv").innerHTML = 
        `Blocks: ${data.total_blocks} | Pending Votes: ${data.pending_transactions} | Total Votes: ${data.total_transactions}`;
    });
}

// Load blockchain on page load
window.onload = function(){
    loadBlockchain();
    loadStats();
};
</script>
</body>
</html>
"""

# --------------------------
# Flask Routes
# --------------------------
@app.route('/')
def home():
    return render_template_string(HTML_PAGE)

@app.route('/transactions/new', methods=['POST'])
def new_transaction():
    values = request.get_json()
    required = ['voter_id', 'candidate', 'location']
    if not all(k in values for k in required):
        return jsonify({'message': 'Missing fields'}), 400
    index = blockchain.add_transaction(values['voter_id'], values['candidate'], values['location'])
    return jsonify({'message': f'Vote will be added to Block {index}'}), 201

@app.route('/mine', methods=['GET'])
def mine_block():
    last_proof = blockchain.last_block.proof
    proof = blockchain.proof_of_work(last_proof)
    # Miner reward
    blockchain.add_transaction(voter_id="0", candidate="Miner", location="Reward")
    block = blockchain.create_block(proof, blockchain.last_block.compute_hash())
    return jsonify({'message': f'Block {block.index} has been mined!'}), 200

@app.route('/chain', methods=['GET'])
def full_chain():
    return jsonify({'chain':[block.__dict__ for block in blockchain.chain], 'length':len(blockchain.chain)}), 200

@app.route('/transactions/clear', methods=['POST'])
def clear_transactions():
    blockchain.pending_transactions = []
    return jsonify({'message':'Pending votes cleared'}),200

@app.route('/stats', methods=['GET'])
def stats():
    total_tx = sum(len(block.transactions) for block in blockchain.chain)
    return jsonify({
        'total_blocks': len(blockchain.chain),
        'pending_transactions': len(blockchain.pending_transactions),
        'total_transactions': total_tx
    })

# --------------------------
# Run Flask
# --------------------------
if __name__ == '__main__':
    app.run(debug=True)

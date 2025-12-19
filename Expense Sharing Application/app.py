from flask import Flask, request, jsonify

app = Flask(__name__)

# In-memory storage
groups = {}
balances = {}

# ---------- Helper Functions ----------

def clean_amount(value):
    value = round(value, 2)
    if value.is_integer():
        return int(value)
    return value

def add_balance(from_user, to_user, amount):
    balances.setdefault(from_user, {})
    balances.setdefault(to_user, {})

    balances[from_user][to_user] = clean_amount(
        balances[from_user].get(to_user, 0) + amount
    )
    balances[to_user][from_user] = clean_amount(
        balances[to_user].get(from_user, 0) - amount
    )

def simplify_balances():
    for user in list(balances.keys()):
        balances[user] = {
            k: v for k, v in balances[user].items() if v != 0
        }

# ---------- Routes ----------

@app.route("/")
def home():
    return "Expense Sharing Backend Running"

# Create Group
@app.route("/groups", methods=["POST"])
def create_group():
    data = request.json
    group = data.get("groupName")
    members = data.get("members")

    if not group or not members:
        return jsonify({"error": "Invalid input"}), 400

    groups.clear()
    balances.clear()

    groups[group] = members
    return jsonify({
        "message": "Group created",
        "group": groups[group]
    })

# Add Expense
@app.route("/expenses", methods=["POST"])
def add_expense():
    data = request.json
    group = data["groupName"]
    paid_by = data["paidBy"]
    amount = data["amount"]
    split_type = data["splitType"]
    splits = data.get("splits", [])

    members = groups.get(group)
    if not members:
        return jsonify({"error": "Group not found"}), 404

    if split_type == "EQUAL":
        share = clean_amount(amount / len(members))
        for m in members:
            if m != paid_by:
                add_balance(m, paid_by, share)

    elif split_type == "EXACT":
        for s in splits:
            add_balance(s["user"], paid_by, clean_amount(s["amount"]))

    elif split_type == "PERCENT":
        for s in splits:
            share = clean_amount(amount * s["percent"] / 100)
            add_balance(s["user"], paid_by, share)

    simplify_balances()
    return jsonify({"message": "Expense added", "balances": balances})

# View Balances
@app.route("/balances", methods=["GET"])
def view_balances():
    return jsonify(balances)

# Settle
@app.route("/settle", methods=["POST"])
def settle():
    data = request.json
    from_user = data["from"]
    to_user = data["to"]

    if from_user in balances and to_user in balances[from_user]:
        balances[from_user][to_user] = 0
        simplify_balances()

    return jsonify({"message": "Settled", "balances": balances})

# ---------- Run ----------
if __name__ == "__main__":
    app.run(debug=True)

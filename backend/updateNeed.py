import json, boto3

db = boto3.resource("dynamodb")
client = db.meta.client

def reply(code, data):
    return {"statusCode": code, "body": json.dumps(data, default=int)}

def lambda_handler(event, context):
    body = json.loads(event["body"])
    new = int(body["requested"])
    key = {"shelterId": body["shelterId"], "item": body["item"]}

    need = db.Table("Needs").get_item(Key=key, ConsistentRead=True).get("Item")
    if not need:
        return reply(404, {"message": "Need not found"})

    mine = [b for b in db.Table("Bundles").scan(ConsistentRead=True)["Items"]
            if b.get("shelterId") == key["shelterId"] and b["item"] == key["item"]
            and b["status"] in ("CLAIMED", "PICKED_UP", "DELIVERED")]
    committed = sum(b["qty"] for b in mine)

    writes, stock, released, redirected = [], {}, [], []
    for b in mine:
        if committed <= new:
            break
        if b["status"] == "DELIVERED":
            continue
        old = b["status"]
        change = {"TableName": "Bundles", "Key": {"bundleId": b["bundleId"]},
            "ConditionExpression": "#s=:old",
            "ExpressionAttributeNames": {"#s": "status"}}
        if old == "CLAIMED":
            change["UpdateExpression"] = "SET #s=:new REMOVE claimedBy, shelterId"
            change["ExpressionAttributeValues"] = {":old": old, ":new": "OPEN"}
            stock[b["pointId"]] = stock.get(b["pointId"], 0) + b["qty"]
            released.append(b["bundleId"])
        else:
            change["UpdateExpression"] = "SET #s=:new"
            change["ExpressionAttributeValues"] = {":old": old, ":new": "REDIRECT"}
            redirected.append(b["bundleId"])
        writes.append({"Update": change})
        committed -= b["qty"]

    for point, qty in stock.items():
        writes.append({"Update": {"TableName": "Stock",
            "Key": {"pointId": point, "item": key["item"]},
            "UpdateExpression": "SET available=available+:q, reserved=reserved-:q",
            "ExpressionAttributeValues": {":q": qty}}})

    # Fails if someone claimed while we were calculating
    writes.append({"Update": {"TableName": "Needs", "Key": key,
        "UpdateExpression": "SET requested=:n, unmet=:u",
        "ConditionExpression": "requested=:r AND unmet=:o",
        "ExpressionAttributeValues": {":n": new, ":u": max(new - committed, 0),
            ":r": need["requested"], ":o": need["unmet"]}}})

    try:
        client.transact_write_items(TransactItems=writes)
    except client.exceptions.TransactionCanceledException:
        return reply(409, {"message": "Data changed, please retry"})

    return reply(200, {"released": released, "redirected": redirected})

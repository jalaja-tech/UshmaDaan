import json, boto3

db = boto3.resource("dynamodb")
client = db.meta.client

RULES = {"pickup": ("CLAIMED", "PICKED_UP"), "deliver": ("PICKED_UP", "DELIVERED"),
         "release": ("CLAIMED", "OPEN"), "return": ("REDIRECT", "OPEN")}

def reply(code, msg):
    return {"statusCode": code, "body": json.dumps({"message": msg})}

def lambda_handler(event, context):
    bid = event["pathParameters"]["id"]
    body = json.loads(event["body"])
    action = body["action"]
    if action not in RULES:
        return reply(400, "Unknown action")
    old, new = RULES[action]

    b = db.Table("Bundles").get_item(Key={"bundleId": bid}, ConsistentRead=True).get("Item")
    if not b:
        return reply(404, "Bundle not found")

    expr = "SET #s=:new"
    if new == "OPEN":
        expr += " REMOVE claimedBy, shelterId"
    writes = [{"Update": {"TableName": "Bundles", "Key": {"bundleId": bid},
        "UpdateExpression": expr,
        "ConditionExpression": "#s=:old AND claimedBy=:v",
        "ExpressionAttributeNames": {"#s": "status"},
        "ExpressionAttributeValues": {":old": old, ":new": new, ":v": body["volunteer"]}}}]

    if action != "pickup":
        change = "SET reserved=reserved-:q"
        if new == "OPEN":
            change += ", available=available+:q"
        writes.append({"Update": {"TableName": "Stock",
            "Key": {"pointId": b["pointId"], "item": b["item"]},
            "UpdateExpression": change,
            "ExpressionAttributeValues": {":q": b["qty"]}}})

    if action == "release":
        writes.append({"Update": {"TableName": "Needs",
            "Key": {"shelterId": b["shelterId"], "item": b["item"]},
            "UpdateExpression": "SET unmet=unmet+:q",
            "ExpressionAttributeValues": {":q": b["qty"]}}})

    try:
        client.transact_write_items(TransactItems=writes)
    except client.exceptions.TransactionCanceledException:
        return reply(409, "Not allowed right now")
    return reply(200, new)

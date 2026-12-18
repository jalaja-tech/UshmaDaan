import json, uuid, boto3

db = boto3.resource("dynamodb")
client = db.meta.client

def reply(code, msg):
    return {"statusCode": code, "body": json.dumps({"message": msg})}

def lambda_handler(event, context):
    body = json.loads(event["body"])
    name = str(body.get("name", "")).strip()[:40]
    item, qty = body.get("item"), int(body.get("qty", 0))
    if not name or not item or not 1 <= qty <= 500:
        return reply(400, "Enter a name and a quantity from 1 to 500")

    if body.get("kind") == "need":
        try:
            db.Table("Needs").put_item(
                Item={"shelterId": name, "item": item, "requested": qty, "unmet": qty},
                ConditionExpression="attribute_not_exists(shelterId)")
        except client.exceptions.ConditionalCheckFailedException:
            return reply(409, "Already requested. Use Update on that card.")
        return reply(200, "Saved")

    client.transact_write_items(TransactItems=[
        {"Put": {"TableName": "Bundles", "Item": {
            "bundleId": "B-" + uuid.uuid4().hex[:8], "pointId": name,
            "item": item, "qty": qty, "status": "OPEN"}}},
        {"Update": {"TableName": "Stock", "Key": {"pointId": name, "item": item},
            "UpdateExpression": "SET available=if_not_exists(available,:z)+:q, reserved=if_not_exists(reserved,:z)",
            "ExpressionAttributeValues": {":q": qty, ":z": 0}}},
    ])
    return reply(200, "Saved")

import json, boto3

db = boto3.resource("dynamodb")
client = db.meta.client

def reply(code, msg):
    return {"statusCode": code, "body": json.dumps({"message": msg})}

def lambda_handler(event, context):
    bid = event["pathParameters"]["id"]
    body = json.loads(event["body"])

    b = db.Table("Bundles").get_item(Key={"bundleId": bid}).get("Item")
    if not b:
        return reply(404, "Bundle not found")
    q = {":q": b["qty"]}

    try:
        client.transact_write_items(TransactItems=[
            # 1. Bundle must still be OPEN
            {"Update": {"TableName": "Bundles",
                "Key": {"bundleId": bid},
                "UpdateExpression": "SET #s=:c, claimedBy=:v, shelterId=:h",
                "ConditionExpression": "#s=:o",
                "ExpressionAttributeNames": {"#s": "status"},
                "ExpressionAttributeValues": {":c": "CLAIMED", ":o": "OPEN",
                    ":v": body["volunteer"], ":h": body["shelterId"]}}},
            # 2. Stock must be available
            {"Update": {"TableName": "Stock",
                "Key": {"pointId": b["pointId"], "item": b["item"]},
                "UpdateExpression": "SET available=available-:q, reserved=reserved+:q",
                "ConditionExpression": "available>=:q",
                "ExpressionAttributeValues": q}},
            # 3. Shelter must still need it
            {"Update": {"TableName": "Needs",
                "Key": {"shelterId": body["shelterId"], "item": b["item"]},
                "UpdateExpression": "SET unmet=unmet-:q",
                "ConditionExpression": "unmet>=:q",
                "ExpressionAttributeValues": q}},
        ])
    except client.exceptions.TransactionCanceledException:
        return reply(409, "Already claimed or no longer needed")

    return reply(200, "Claimed")

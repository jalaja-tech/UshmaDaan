import json, boto3

db = boto3.resource("dynamodb")

def lambda_handler(event, context):
    data = {name: db.Table(name).scan()["Items"]
            for name in ["Bundles", "Stock", "Needs"]}
    return {"statusCode": 200, "body": json.dumps(data, default=int)}

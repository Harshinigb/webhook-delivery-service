import json
import os
import boto3

dynamodb = boto3.resource("dynamodb")
events_table = dynamodb.Table(os.environ["EVENTS_TABLE"])


def lambda_handler(event, context):
    event_id = event["pathParameters"]["eventId"]
    item = events_table.get_item(Key={"eventId": event_id}).get("Item")
    if not item:
        return {"statusCode": 404, "body": json.dumps({"error": "Not found"})}
    return {"statusCode": 200, "body": json.dumps(item, default=str)}
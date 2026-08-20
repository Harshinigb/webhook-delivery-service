import json
import os
import uuid
import time
import boto3

dynamodb = boto3.resource("dynamodb")
sqs = boto3.client("sqs")

events_table = dynamodb.Table(os.environ["EVENTS_TABLE"])
subs_table = dynamodb.Table(os.environ["SUBSCRIPTIONS_TABLE"])
queue_url = os.environ["DELIVERY_QUEUE_URL"]


def lambda_handler(event, context):
    body = json.loads(event["body"])
    customer_id = body["customerId"]
    event_type = body["eventType"]
    payload = body["payload"]

    sub = subs_table.get_item(Key={"customerId": customer_id, "eventType": event_type}).get("Item")
    if not sub:
        return {"statusCode": 404, "body": json.dumps({"error": "No subscription found"})}

    event_id = str(uuid.uuid4())
    events_table.put_item(Item={
        "eventId": event_id,
        "customerId": customer_id,
        "eventType": event_type,
        "payload": payload,
        "targetUrl": sub["targetUrl"],
        "status": "pending",
        "attemptCount": 0,
        "createdAt": int(time.time()),
    })

    sqs.send_message(QueueUrl=queue_url, MessageBody=json.dumps({"eventId": event_id}))

    return {"statusCode": 202, "body": json.dumps({"eventId": event_id, "status": "queued"})}
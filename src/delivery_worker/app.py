from decimal import Decimal
import json
import os
import time
import urllib.request
import urllib.error
import boto3

dynamodb = boto3.resource("dynamodb")
events_table = dynamodb.Table(os.environ["EVENTS_TABLE"])


def lambda_handler(event, context):
    # This function is triggered by SQS, not API Gateway — 'event' has a
    # different shape: a list of queue messages ('Records').
    for record in event["Records"]:
        body = json.loads(record["body"])
        event_id = body["eventId"]

        item = events_table.get_item(Key={"eventId": event_id}).get("Item")
        if not item:
            continue

        target_url = item["targetUrl"]
        def decimal_default(obj):
            if isinstance(obj, Decimal):
                return int(obj) if obj % 1 == 0 else float(obj)
            raise TypeError

        payload = json.dumps(item["payload"], default=decimal_default).encode("utf-8")
        attempt = item.get("attemptCount", 0) + 1

        try:
            req = urllib.request.Request(
                target_url, data=payload,
                headers={"Content-Type": "application/json"}, method="POST",
            )
            urllib.request.urlopen(req, timeout=5)

            events_table.update_item(
                Key={"eventId": event_id},
                UpdateExpression="SET #s = :s, attemptCount = :a, lastAttemptAt = :t",
                ExpressionAttributeNames={"#s": "status"},
                ExpressionAttributeValues={":s": "delivered", ":a": attempt, ":t": int(time.time())},
            )
        except (urllib.error.URLError, urllib.error.HTTPError) as e:
            events_table.update_item(
                Key={"eventId": event_id},
                UpdateExpression="SET #s = :s, attemptCount = :a, lastAttemptAt = :t",
                ExpressionAttributeNames={"#s": "status"},
                ExpressionAttributeValues={":s": "retrying", ":a": attempt, ":t": int(time.time())},
            )
            # Re-raising tells SQS "this failed" — SQS then automatically
            # retries it later (with its own backoff via visibility timeout),
            # and after maxReceiveCount failures, moves it to the DLQ for us.
            raise e
import json
import os
import uuid
import time
import boto3

# boto3 is AWS's official Python SDK — the library that lets Python code
# talk to AWS services like DynamoDB. It's pre-installed in the Lambda
# runtime, so we don't need to worry about packaging it ourselves.
dynamodb = boto3.resource("dynamodb")

# We never hardcode the table name in code. Instead we read it from an
# environment variable, which we'll set later in template.yaml. This means
# the same code works for a "dev" table and a "prod" table without changes.
table = dynamodb.Table(os.environ["SUBSCRIPTIONS_TABLE"])


def lambda_handler(event, context):
    """
    This is the entry point AWS calls when API Gateway receives a request.
    'event' contains everything about that HTTP request (headers, body, path).
    'context' contains runtime info (request ID, time remaining, etc.) —
    we don't need it for this function, but it's always passed in.
    """

    # event["body"] is the raw JSON string sent by the client (e.g. from Postman).
    # API Gateway always hands it to us as a string, so we parse it ourselves.
    body = json.loads(event["body"])

    customer_id = body["customerId"]
    event_type = body["eventType"]
    target_url = body["targetUrl"]

    # Write the new subscription item into DynamoDB.
    # This matches the schema we designed: customerId = partition key,
    # eventType = sort key.
    table.put_item(
        Item={
            "customerId": customer_id,
            "eventType": event_type,
            "targetUrl": target_url,
            "active": True,
            "createdAt": int(time.time()),
        }
    )

    # Every Lambda hooked up to API Gateway MUST return a response in this
    # exact shape: statusCode + a body that's a JSON *string* (not a dict).
    # If you skip this shape, API Gateway won't know how to send a valid
    # HTTP response back to the client.
    return {
        "statusCode": 201,
        "body": json.dumps({
            "message": "Subscription created",
            "customerId": customer_id,
            "eventType": event_type,
        }),
    }
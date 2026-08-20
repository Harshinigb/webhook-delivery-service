# Webhook Delivery Service

A multi-tier serverless webhook delivery system built on AWS, with full observability via CloudWatch and X-Ray.

## What it does

Customers subscribe a URL to specific event types. When an event fires, the system
attempts delivery, automatically retries on failure via SQS, and moves permanently
failed deliveries to a dead-letter queue after 5 attempts — instead of losing them silently.

## Architecture

- **API Gateway** — public REST API, routes requests to Lambda
- **Lambda (4 functions)** — subscription management, event ingestion, async delivery worker, status lookup
- **DynamoDB** — Subscriptions table (customerId + eventType keys) and Events table
- **SQS + Dead Letter Queue** — decouples ingestion from delivery, handles retries automatically
- **CloudWatch + X-Ray** — dashboards, alarms, and distributed tracing across the whole request lifecycle

![Architecture diagram](architecture.png)

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | /subscriptions | Register a webhook URL for an event type |
| POST | /events | Trigger an event, queues it for delivery |
| GET | /events/{eventId} | Check delivery status |

## Example usage

\`\`\`bash
curl -X POST https://YOUR_API_URL/subscriptions \
  -H "Content-Type: application/json" \
  -d '{"customerId":"acme","eventType":"payment.success","targetUrl":"https://example.com/hook"}'

curl -X POST https://YOUR_API_URL/events \
  -H "Content-Type: application/json" \
  -d '{"customerId":"acme","eventType":"payment.success","payload":{"amount":100}}'
\`\`\`

## Observability

- **CloudWatch Dashboard** — invocations, errors, delivery latency, and queue depth across all functions
- **CloudWatch Alarm** — fires when any message lands in the dead-letter queue
- **Structured logs** — every Lambda logs to CloudWatch automatically

![Dashboard](dashboard.png)

## A real bug I hit and fixed

DynamoDB returns numeric fields as Python `Decimal` objects, not native `int`/`float`.
The delivery worker crashed with `TypeError: Object of type Decimal is not JSON serializable`
when trying to re-serialize a stored payload. Fixed by adding a custom `default` handler
to `json.dumps()` that converts `Decimal` to `int`/`float` before encoding. Found and
diagnosed entirely through CloudWatch Logs.

## 📁 Project Structure
 
```text
webhook-delivery-service/
│
├── template.yaml
│
├── src/
│   ├── create_subscription/
│   │   └── app.py
│   ├── trigger_event/
│   │   └── app.py
│   ├── delivery_worker/
│   │   └── app.py
│   └── get_status/
│       └── app.py
│
├── architecture.png
├── dashboard.png
├── samconfig.toml
└── README.md
```

## Tech stack

AWS Lambda, API Gateway, DynamoDB, SQS, CloudWatch, X-Ray, AWS SAM (Python 3.13)

## Deploy it yourself

\`\`\`bash
sam build
sam deploy --guided
\`\`\`

## 🧹 Delete AWS Resources
 
```bash
sam delete
```
 
Run this when the project is no longer needed, to avoid unnecessary AWS charges.

## 👩‍💻 Author
 
**Harshini GB**

Built as a hands-on AWS learning project.
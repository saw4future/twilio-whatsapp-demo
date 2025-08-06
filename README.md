# Twilio WhatsApp FastAPI Demo

Bidirectional WhatsApp messaging using Twilio and FastAPI with Docker support.

## Setup

1. **Clone and configure:**
```bash
git clone https://github.com/saw4future/twilio-whatsapp-demo.git
cd twilio-whatsapp-demo
cp .env.example .env
```

2. **Update `.env` with your Twilio credentials**

3. **Run with Docker:**
```bash
docker-compose up --build
```

## Endpoints

- `GET /` - Web interface
- `POST /send-message` - Send WhatsApp message
- `POST /send-order` - Send order notifications
- `POST /webhook` - Twilio webhook endpoint

## Webhook Setup

Configure Twilio webhook URL to:
```
http://YOUR_SERVER_IP:8000/webhook
```

## API Usage

**Send Order:**
```bash
curl -X POST "http://localhost:8000/send-order" \
     -H "Content-Type: application/json" \
     -d '{"order_id": "ORD-12345"}'
```
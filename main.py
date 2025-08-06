from fastapi import FastAPI, Form, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi import Request
from twilio.rest import Client
from twilio.twiml.messaging_response import MessagingResponse
from pydantic import BaseModel
from datetime import datetime
from dotenv import load_dotenv
import os

load_dotenv()

app = FastAPI(title="Twilio WhatsApp Demo")
templates = Jinja2Templates(directory="templates")

# Store messages for display
webhook_messages = []
sent_messages = []

# Twilio configuration from environment
ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID')
AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN')
TWILIO_WHATSAPP_NUMBER = os.getenv('TWILIO_WHATSAPP_NUMBER')
DEMO_PHONE = os.getenv('DEMO_PHONE')
STORE_OWNER_PHONE = os.getenv('STORE_OWNER_PHONE')
TEMPLATE_APPOINTMENT = os.getenv('TEMPLATE_APPOINTMENT')
TEMPLATE_ORDER = os.getenv('TEMPLATE_ORDER')
TEMPLATE_VERIFICATION = os.getenv('TEMPLATE_VERIFICATION')

client = Client(ACCOUNT_SID, AUTH_TOKEN)

class MessageRequest(BaseModel):
    to: str
    message: str

class TemplateRequest(BaseModel):
    to: str
    template_type: str  # 'appointment', 'order', 'verification'
    variables: dict

class OrderRequest(BaseModel):
    order_id: str

@app.post("/send-message")
async def send_whatsapp_message(request: MessageRequest):
    """Send WhatsApp message to user"""
    try:
        message = client.messages.create(
            from_=TWILIO_WHATSAPP_NUMBER,
            body=request.message,
            to=f'whatsapp:{request.to}'
        )
        # Store sent message
        sent_data = {
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "type": "normal",
            "message": request.message,
            "to": request.to
        }
        sent_messages.append(sent_data)
        if len(sent_messages) > 10:
            sent_messages.pop(0)
        return {"status": "sent", "message_sid": message.sid, "to": request.to}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/send-template")
async def send_template_message(request: TemplateRequest):
    """Send WhatsApp template message"""
    templates = {
        'appointment': TEMPLATE_APPOINTMENT,
        'order': TEMPLATE_ORDER, 
        'verification': TEMPLATE_VERIFICATION
    }
    
    try:
        message = client.messages.create(
            from_=TWILIO_WHATSAPP_NUMBER,
            content_sid=templates[request.template_type],
            content_variables=str(request.variables).replace("'", '"'),
            to=f'whatsapp:{request.to}'
        )
        # Store sent template
        sent_data = {
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "type": f"template-{request.template_type}",
            "message": f"Template: {request.template_type} with variables {request.variables}",
            "to": request.to
        }
        sent_messages.append(sent_data)
        if len(sent_messages) > 10:
            sent_messages.pop(0)
        return {"status": "sent", "message_sid": message.sid, "to": request.to}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/webhook")
async def whatsapp_webhook(
    From: str = Form(...),
    Body: str = Form(...),
    MessageSid: str = Form(...)
):
    """Receive incoming WhatsApp messages"""
    incoming_msg = Body.lower()
    sender = From
    
    # Enhanced response logic
    if "hello" in incoming_msg or "hi" in incoming_msg:
        reply = "Hi! 👋 I can help you with:\n• Type 'appointment' for appointment reminders\n• Type 'order' for order notifications\n• Type 'verify' for verification codes"
    elif "confirm" in incoming_msg:
        reply = "✅ Confirmed! Your request has been processed successfully. Thank you!"
    elif "cancel" in incoming_msg:
        reply = "❌ Cancelled! Your request has been cancelled. If you need help, just ask!"
    elif "reschedule" in incoming_msg:
        reply = "📅 Reschedule requested! Please let us know your preferred date and time."
    elif "appointment" in incoming_msg:
        reply = "📅 Your appointment is coming up on 12/1 at 3pm. Reply 'confirm' to confirm or 'reschedule' to change."
    elif "order" in incoming_msg:
        reply = "📦 Thank you for your order! Your delivery is scheduled for 12/1 at 3pm. Reply 'confirm' or 'reschedule'."
    elif "verify" in incoming_msg or "code" in incoming_msg:
        reply = "🔐 Your verification code is: 409173. For security, don't share this code."
    elif "status" in incoming_msg:
        reply = "📋 Your request is being processed. We'll update you soon!"
    else:
        reply = f"Thanks for: '{Body}' 💬\nTry: 'hello', 'appointment', 'order', 'verify', 'confirm', 'cancel', or 'reschedule'"
    
    # Send actual WhatsApp message as reply
    try:
        message = client.messages.create(
            from_=TWILIO_WHATSAPP_NUMBER,
            body=reply,
            to=sender
        )
        print(f"✅ Reply sent: {message.sid}")
    except Exception as e:
        print(f"❌ Reply failed: {e}")
    
    # Store webhook for display
    webhook_data = {
        "timestamp": datetime.now().strftime("%H:%M:%S"),
        "from": sender,
        "message": Body,
        "reply": reply
    }
    webhook_messages.append(webhook_data)
    if len(webhook_messages) > 10:  # Keep only last 10
        webhook_messages.pop(0)
    
    print(f"Received from {sender}: {Body}")
    print(f"Replied: {reply}")
    
    # Return empty TwiML response since we're sending message directly
    return MessagingResponse()

@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/webhooks")
async def get_webhooks():
    """Get recent webhook messages"""
    return JSONResponse(webhook_messages)

@app.get("/sent-messages")
async def get_sent_messages():
    """Get recent sent messages"""
    return JSONResponse(sent_messages)

@app.post("/send-order")
async def send_order_message(request: OrderRequest):
    """Send order notification to both user and store owner with different messages"""
    user_message = f"📦 Order #{request.order_id} confirmed! Your order is being prepared and will be ready soon. Thank you for your purchase!"
    store_message = f"📝 New Order Alert! Order #{request.order_id} has been placed and needs to be prepared."
    
    results = []
    
    # Send to user
    try:
        message = client.messages.create(
            from_=TWILIO_WHATSAPP_NUMBER,
            body=user_message,
            to=f'whatsapp:{DEMO_PHONE}'
        )
        results.append({"recipient": "user", "status": "sent", "message_sid": message.sid})
        sent_messages.append({
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "type": "order",
            "message": user_message,
            "to": DEMO_PHONE
        })
    except Exception as e:
        results.append({"recipient": "user", "status": "failed", "error": str(e)})
    
    # Send to store owner
    try:
        message = client.messages.create(
            from_=TWILIO_WHATSAPP_NUMBER,
            body=store_message,
            to=f'whatsapp:{STORE_OWNER_PHONE}'
        )
        results.append({"recipient": "store_owner", "status": "sent", "message_sid": message.sid})
        sent_messages.append({
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "type": "order",
            "message": store_message,
            "to": STORE_OWNER_PHONE
        })
    except Exception as e:
        results.append({"recipient": "store_owner", "status": "failed", "error": str(e)})
    
    # Keep only last 10 messages
    while len(sent_messages) > 10:
        sent_messages.pop(0)
    
    return {"order_id": request.order_id, "results": results}

async def send_demo_messages():
    """Send demo messages on startup"""
    if not DEMO_PHONE:
        print("⚠️ DEMO_PHONE not set, skipping demo messages")
        return
        
    # Send normal message
    try:
        message = client.messages.create(
            from_=TWILIO_WHATSAPP_NUMBER,
            body="🚀 Server started! Reply 'hello' to see options.",
            to=f'whatsapp:{DEMO_PHONE}'
        )
        print(f"✅ Normal message sent: {message.sid}")
    except Exception as e:
        print(f"❌ Normal message failed: {e}")
    
    # Send appointment template
    try:
        message = client.messages.create(
            from_=TWILIO_WHATSAPP_NUMBER,
            content_sid=TEMPLATE_APPOINTMENT,
            content_variables='{"1":"12/1","2":"3pm"}',
            to=f'whatsapp:{DEMO_PHONE}'
        )
        print(f"✅ Appointment template sent: {message.sid}")
    except Exception as e:
        print(f"❌ Appointment template failed: {e}")

if __name__ == "__main__":
    import uvicorn
    import asyncio
    
    # Send demo messages
    asyncio.run(send_demo_messages())
    
    print("\n🔗 IMPORTANT: Update Twilio webhook URL to:")
    print("   http://your-ngrok-url.ngrok.io/webhook")
    print("\n🚀 Starting server...")
    
    uvicorn.run(app, host="0.0.0.0", port=8000)
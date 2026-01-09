import os
import json
import uvicorn
from fastapi import FastAPI, Request, Response, HTTPException, status, Query
from utils.whatsapp_utils import process_whatsapp_message, is_valid_whatsapp_message
from utils.security import signature_required
from utils.logger import get_logger
from dotenv import load_dotenv

load_dotenv()
logger = get_logger('WA_API')

app = FastAPI(
    title="NBA Agent App",
    description="A FastAPI for NBA agent with WhatsApp integration",
    version="1.0.0"
)

@app.get("/ping")
async def ping():
    return {"message": "pong"}

@app.get("/webhook")
async def webhook_verify(
    request: Request,
    hub_mode: str = Query(..., alias="hub.mode"),
    hub_verify_token: str = Query(..., alias="hub.verify_token"),
    hub_challenge: str = Query(..., alias="hub.challenge")
):
    """
    Verify the webhook for WhatsApp API (Initial use).    
    """
    logger.info(f"Received webhook request with params: mode={hub_mode}, token={hub_verify_token}, challenge={hub_challenge}")
    VERIFY_TOKEN = os.environ.get('VERIFY_TOKEN')

    if not all([hub_mode, hub_verify_token]):
        logger.info("MISSING_PARAMETER - HubMode or HubVerifyToken")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing required parameters"
        )        
    logger.info(f"Mode = {hub_mode == 'subscribe'}, Token match = {hub_verify_token == VERIFY_TOKEN}")
    if hub_mode == "subscribe" and hub_verify_token == VERIFY_TOKEN:
        logger.info("WEBHOOK_VERIFIED")
        return Response(
            content=hub_challenge,
            status_code=status.HTTP_200_OK,
            media_type="text/plain"
        )
    else:
        logger.info("VERIFICATION_FAILED")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Verification failed"
        )

# TODO: Signature good to have but having issue - need to test properly
@signature_required
@app.post("/webhook")
async def webhook_handler(request: Request):
    """
    Handle incoming webhook events from the WhatsApp API.
    
    This endpoint processes incoming WhatsApp messages and other events,
    such as delivery statuses. If the event is a valid message, it gets
    processed. If the incoming payload is not a recognized WhatsApp event,
    an error is returned.
    
    Every message send will trigger 4 HTTP requests to your webhook: 
    message, sent, delivered, read.
    """
    try:
        body = await request.json()
        logger.info(f"Received webhook payload: {json.dumps(body, indent=2)}")

        if (
            body.get("entry", [{}])[0]
            .get("changes", [{}])[0]
            .get("value", {})
            .get("statuses")
        ):
            logger.info("Received a WhatsApp status update.")
            return {"status": "ok"}
            
        if is_valid_whatsapp_message(body):
            logger.info("Received a valid message")
            process_whatsapp_message(body)
            return {"status": "ok"}
        else:
            logger.warning("Not a valid WhatsApp message")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Not a WhatsApp API event"
            )
            
    except json.JSONDecodeError:
        logger.error("Failed to decode JSON")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON provided"
        )
    except Exception as e:
        logger.error(f"Error processing webhook: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error processing webhook"
        )

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

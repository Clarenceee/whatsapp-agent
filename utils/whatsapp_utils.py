import json
import requests
import os
from utils.logger import get_logger
from dotenv import load_dotenv

load_dotenv()
logger = get_logger('WA_UTILS')


def get_text_message_input(recipient, text):
    return json.dumps(
        {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": recipient,
            "type": "text",
            "text": {"preview_url": False, "body": text},
        }
    )

def generate_response(query: str, user_id: str):
    BASE_URL = "http://localhost:5050"
    url = f"{BASE_URL}/query"
    headers = {"Content-Type": "application/json"}

    payload = {
        "query": query,
        "user_id": user_id,
    }

    try:
        response = requests.post(url, json=payload, headers=headers)
        response.raise_for_status() 
        print(response.json())
    except requests.exceptions.RequestException as e:
        print(
            {
                "error": str(e),
                "status_code": getattr(e.response, 'status_code', None) if hasattr(e, 'response') else None
            }
        )

    return response.json()['response']


def send_message(data):
    headers = {
        "Content-type": "application/json",
        "Authorization": f"Bearer {os.environ['ACCESS_TOKEN']}",
    }

    url = f"https://graph.facebook.com/{os.environ['VERSION']}/{os.environ['PHONE_NUMBER_ID']}/messages"

    try:
        logger.info(f"Sending message to {os.environ['RECIPIENT_WAID']}: {data}")
        response = requests.post(
            url, data=data, headers=headers
        )
        response.raise_for_status()  # Raises an HTTPError if the HTTP request returned an unsuccessful status code
    except Exception as e:
        logger.error(f"Request failed due to: {e}")
        return {"status": "error", "message": "Failed to send message"}



def process_whatsapp_message(body):
    print('='*50)
    print(f"Received Body = {body}")
    wa_id = body["entry"][0]["changes"][0]["value"]["contacts"][0]["wa_id"]
    name = body["entry"][0]["changes"][0]["value"]["contacts"][0]["profile"]["name"]

    message = body["entry"][0]["changes"][0]["value"]["messages"][0]
    message_body = message["text"]["body"]
    logger.info(f"Message Body Text = {message_body}")

    # TODO: Link to NBA Bot
    response = generate_response(message_body, wa_id)
    logger.info(f"Response = {response}")

    data = get_text_message_input(os.environ["RECIPIENT_WAID"], response)
    send_message(data)
    print('='*50)


def is_valid_whatsapp_message(body):
    """
    Check if the incoming webhook event has a valid WhatsApp message structure.
    """
    return (
        body.get("object")
        and body.get("entry")
        and body["entry"][0].get("changes")
        and body["entry"][0]["changes"][0].get("value")
        and body["entry"][0]["changes"][0]["value"].get("messages")
        and body["entry"][0]["changes"][0]["value"]["messages"][0]
    )

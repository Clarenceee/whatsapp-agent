from functools import wraps
from typing import Callable, Any
import hashlib
import hmac
import os
from fastapi import Request, HTTPException, status
from utils.logger import get_logger

logger = get_logger('SECURITY')

def validate_signature(payload: bytes, signature: str) -> bool:
    """
    Validate the incoming payload's signature against our expected signature.
    
    Args:
        payload: The raw request body as bytes
        signature: The signature from X-Hub-Signature-256 header (without 'sha256=' prefix)
        
    Returns:
        bool: True if signature is valid, False otherwise
    """
    app_secret = os.environ.get("APP_SECRET")
    if not app_secret:
        logger.error("APP_SECRET not found in environment variables")
        return False
        
    expected_signature = hmac.new(
        app_secret.encode("latin-1"),
        msg=payload,
        digestmod=hashlib.sha256,
    ).hexdigest()

    return hmac.compare_digest(expected_signature, signature)


def signature_required(func: Callable) -> Callable:
    """
    Decorator to ensure that incoming requests to our webhook are valid and signed with the correct signature.
    
    Args:
        func: The route function to protect
        
    Returns:
        The decorated route function with signature validation
    """
    
    @wraps(func)
    async def wrapper(request: Request, *args: Any, **kwargs: Any) -> Any:
        # Get the signature from the header
        signature_header = request.headers.get("X-Hub-Signature-256", "")
        
        if not signature_header.startswith("sha256="):
            logger.warning("Invalid signature header format")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid signature header format"
            )
            
        signature = signature_header[7:]  # Remove 'sha256=' prefix
        
        # Get the raw request body
        body = await request.body()
        
        if not validate_signature(body, signature):
            logger.warning("Signature verification failed")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid signature"
            )
            
        # If we got here, the signature is valid
        logger.debug("Signature validation successful")
        
        # Create a new request with the body stored for later use
        request.state.body = body
        
        # Call the original function
        return await func(request, *args, **kwargs)
        
    return wrapper
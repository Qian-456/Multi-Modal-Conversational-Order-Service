from langchain_core.tools import tool
from common_core.database import aget_order
from common_core.config import settings
from tenacity import retry, stop_after_attempt, wait_exponential, before_sleep_log
from common_core.logger import logger

def normalize_order_id(order_id: str) -> str:
    """
    Normalize the order ID by converting to uppercase and removing hyphens.
    Validates that it starts with 'ORD' followed by digits.

    Args:
        order_id (str): The input order ID string.

    Returns:
        str: The normalized order ID (e.g., "ORD123").

    Raises:
        ValueError: If the format is invalid.
    """
    if not order_id:
        raise ValueError("Order ID cannot be empty.")
    
    # 1. Convert to uppercase
    # 2. Remove hyphens
    normalized = order_id.upper().replace("-", "").strip()
    
    # 3. If it's all digits, prefix with "ORD"
    if normalized.isdigit():
        normalized = "ORD" + normalized
    # 4. Validate format: Starts with "ORD" followed by digits
    if not normalized.startswith("ORD") or not normalized[3:].isdigit():
        raise ValueError(f"Invalid Order ID format: '{order_id}'. It must start with 'ORD' followed by numbers (e.g., 'ORD123' or 'ord-123').")
        
    return normalized

@tool
async def query_order(order_id: str) -> dict:
    """
    Query order details by order_id.
    
    This tool normalizes the order ID (e.g., 'ord-123' -> 'ORD123') and queries the database.
    It returns a structured dictionary with order details or error information.
    """
    try:
        normalized_id = normalize_order_id(order_id)
    except ValueError as e:
        # Return user-friendly error message asking for re-entry
        return {"error": str(e) + " Please provide a correct Order ID (e.g., ORD123)."}

    # Define retry logic for the database operation using tenacity
    # We retry 3 times with exponential backoff (1s, 2s, 4s...)
    @retry(
        stop=stop_after_attempt(3), 
        wait=wait_exponential(multiplier=1, min=1, max=10), 
        reraise=True,
        before_sleep=before_sleep_log(logger, "WARNING") # Use "WARNING" string for loguru compatibility if needed, or just logger.warning
    )
    async def _fetch_order_with_retry(oid: str):
        return await aget_order(settings.DB_PATH, oid)

    try:
        # Execute the resilient DB call
        order = await _fetch_order_with_retry(normalized_id)
        
        # Check if DB layer returned an error (e.g. circuit breaker open)
        if order and "error" in order:
            return {"error": order["error"]}
            
        if not order:
             return {"error": f"Order with ID {normalized_id} not found."}
             
        return {
            "order_id": order['order_id'],
            "status": order['status'],
            "items": order['items']
        }
        
    except Exception as e:
        logger.error(f"Error querying order {normalized_id}: {e}")
        # Improve error message to be more specific if possible, or keep generic but less alarming
        return {"error": f"Unable to retrieve details for order {normalized_id}. Please check the ID and try again, or contact support."}

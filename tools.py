from langchain_core.tools import tool
from common_core.database import get_order

@tool
def query_order(order_id: str) -> str:
    """Query order details by order_id."""
    order = get_order("orders.db", order_id)
    if order:
        return f"Order ID: {order['order_id']}, Status: {order['status']}, Items: {order['items']}"
    return f"Order with ID {order_id} not found."

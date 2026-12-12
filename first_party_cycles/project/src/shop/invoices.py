from shop.orders import Order
from shop.pricing import line_total


def render(order: Order) -> str:
    if not isinstance(order, Order):
        raise TypeError(f"expected an Order, got {type(order).__name__}")
    rows = [f"Invoice for {order.customer.name}"]
    for product, quantity in order.lines:
        rows.append(f"{product.sku} x{quantity} = {line_total(product, quantity)}")
    rows.append(f"Total: {order.total()}")
    return "\n".join(rows)

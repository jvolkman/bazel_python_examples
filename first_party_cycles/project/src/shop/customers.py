from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from shop.orders import Order


@dataclass
class Customer:
    name: str
    orders: list[Order] = field(default_factory=list)

    def total_spent(self) -> int:
        return sum(order.total() for order in self.orders)

from __future__ import annotations

from dataclasses import dataclass, field

from shop.catalog import Product
from shop.customers import Customer


@dataclass
class Order:
    customer: Customer
    lines: list[tuple[Product, int]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.customer.orders.append(self)

    def add(self, product: Product, quantity: int) -> None:
        self.lines.append((product, quantity))

    def total(self) -> int:
        from shop.pricing import line_total

        return sum(line_total(product, quantity) for product, quantity in self.lines)

    def invoice(self) -> str:
        from shop.invoices import render

        return render(self)

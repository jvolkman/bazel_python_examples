from dataclasses import dataclass


@dataclass(frozen=True)
class Product:
    sku: str
    unit_price: int

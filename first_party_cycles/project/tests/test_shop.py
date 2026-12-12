import unittest

from shop.catalog import Product
from shop.customers import Customer
from shop.orders import Order


class ShopTest(unittest.TestCase):
    def test_deferred_imports_resolve_at_runtime(self) -> None:
        customer = Customer("Ada")
        order = Order(customer)
        order.add(Product("pen", 3), 2)
        order.add(Product("paper", 1), 10)

        self.assertEqual(order.total(), 15)
        self.assertEqual(customer.total_spent(), 15)
        self.assertEqual(
            order.invoice(),
            "Invoice for Ada\npen x2 = 6\npaper x10 = 9\nTotal: 15",
        )


if __name__ == "__main__":
    unittest.main()

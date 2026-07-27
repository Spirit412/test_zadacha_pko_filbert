"""Юнит-тесты Pydantic-моделей: Product, PaymentInfo, ShippingInfo, PriceInfo, OrderData."""

import pytest
from pydantic import ValidationError

from models import OrderData, PaymentInfo, PriceInfo, Product, ShippingInfo


class TestProduct:
    """Модель товара."""

    def test_valid_product(self) -> None:
        product = Product(
            name="Sauce Labs Backpack",
            description="A cool backpack",
            price="$29.99",
        )
        assert product.name == "Sauce Labs Backpack"
        assert product.description == "A cool backpack"
        assert product.price == "$29.99"

    def test_missing_name_raises(self) -> None:
        with pytest.raises(ValidationError):
            Product(description="desc", price="$10.00")  # type: ignore[arg-type]

    def test_missing_description_raises(self) -> None:
        with pytest.raises(ValidationError):
            Product(name="test", price="$10.00")  # type: ignore[arg-type]

    def test_missing_price_raises(self) -> None:
        with pytest.raises(ValidationError):
            Product(name="test", description="desc")  # type: ignore[arg-type]

    def test_wrong_type_raises(self) -> None:
        with pytest.raises(ValidationError):
            Product(name=42, description="desc", price="$10.00")  # type: ignore[arg-type]

    def test_model_dump(self) -> None:
        product = Product(name="Test", description="Desc", price="$1.00")
        dumped = product.model_dump()
        assert dumped == {"name": "Test", "description": "Desc", "price": "$1.00"}


class TestPaymentInfo:
    """Модель платёжной информации."""

    def test_valid(self) -> None:
        p = PaymentInfo(card_info="SauceCard #31337")
        assert p.card_info == "SauceCard #31337"

    def test_missing_raises(self) -> None:
        with pytest.raises(ValidationError):
            PaymentInfo()  # type: ignore[call-arg]


class TestShippingInfo:
    """Модель информации о доставке."""

    def test_valid(self) -> None:
        s = ShippingInfo(delivery="Free Pony Express Delivery!")
        assert s.delivery == "Free Pony Express Delivery!"

    def test_missing_raises(self) -> None:
        with pytest.raises(ValidationError):
            ShippingInfo()  # type: ignore[call-arg]


class TestPriceInfo:
    """Модель цен заказа."""

    def test_valid(self) -> None:
        p = PriceInfo(item_total="$45.98", tax="$3.68", total="$49.66")
        assert p.item_total == "$45.98"
        assert p.tax == "$3.68"
        assert p.total == "$49.66"

    def test_missing_field_raises(self) -> None:
        with pytest.raises(ValidationError):
            PriceInfo(item_total="$1.00", tax="$0.10")  # type: ignore[call-arg]


class TestOrderData:
    """Агрегатная модель заказа."""

    @staticmethod
    def _sample_order() -> OrderData:
        return OrderData(
            products=[
                Product(name="Backpack", description="desc", price="$29.99"),
            ],
            payment=PaymentInfo(card_info="Card #1"),
            shipping=ShippingInfo(delivery="Fast"),
            price=PriceInfo(item_total="$29.99", tax="$2.40", total="$32.39"),
        )

    def test_valid_order(self) -> None:
        order = self._sample_order()
        assert len(order.products) == 1
        assert order.payment.card_info == "Card #1"
        assert order.shipping.delivery == "Fast"
        assert order.price.total == "$32.39"

    def test_empty_products_allowed(self) -> None:
        order = OrderData(
            products=[],
            payment=PaymentInfo(card_info="Card"),
            shipping=ShippingInfo(delivery="None"),
            price=PriceInfo(item_total="$0.00", tax="$0.00", total="$0.00"),
        )
        assert order.products == []

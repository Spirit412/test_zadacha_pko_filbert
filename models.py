from pydantic import BaseModel, Field


class Product(BaseModel):
    """Товар из каталога saucedemo.com."""

    name: str
    description: str
    price: str = Field(..., description='храним как строку: "$29.99"')


class PaymentInfo(BaseModel):
    """Информация о платеже со страницы подтверждения заказа."""

    card_info: str = Field(
        ..., description='например "SauceCard #31337"'
    )


class ShippingInfo(BaseModel):
    """Информация о доставке со страницы подтверждения заказа."""

    delivery: str = Field(
        ..., description='например "Free Pony Express Delivery!"'
    )


class PriceInfo(BaseModel):
    """Ценовая информация заказа."""

    item_total: str
    tax: str
    total: str


class OrderData(BaseModel):
    """Полная информация о заказе — объединяет все данные."""

    products: list[Product]
    payment: PaymentInfo
    shipping: ShippingInfo
    price: PriceInfo

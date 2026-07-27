from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

from logger import Logger
from models import Product

if TYPE_CHECKING:
    from browser import SauceDemoBrowser

log = Logger.get("cart")


class CartManager:
    """Управляет внутренним списком товаров отдельно от корзины на сайте.

    Внутренняя структура данных — list[Product] (Pydantic-модели, не dict).
    Полностью отделена от браузера выполняется без каких-либо действий на сайте.

    Attributes:
        products: Текущий список товаров во внутренней структуре.
    """

    def __init__(self, products: Sequence[Product]) -> None:
        """Создать менеджер с начальным списком товаров.

        Args:
            products: Начальный список товаров (обычно из extract_product_info).
        """
        self._products: list[Product] = list(products)
        log.debug("CartManager создан с %d товарами", len(self._products))

    @property
    def products(self) -> list[Product]:
        """Текущий список товаров."""
        return self._products

    @property
    def product_count(self) -> int:
        """Количество товаров."""
        return len(self._products)

    def remove_by_slug(self, slug: str) -> Product | None:
        """Удалить товар из внутренней структуры по data-test-суффиксу.

        Работает только с внутренним списком — сайт НЕ затрагивается.

        Args:
            slug: data-test-суффикс товара, например 'sauce-labs-bike-light'.

        Returns:
            Удалённый товар или None, если товар не найден.
        """
        from browser import SauceDemoBrowser

        before = self.product_count
        removed: Product | None = None
        kept: list[Product] = []
        for product in self._products:
            if SauceDemoBrowser.product_name_to_slug(product.name) == slug:
                removed = product
            else:
                kept.append(product)
        self._products = kept
        if removed:
            log.debug("Удалён из внутренней структуры: %s (%s)", removed.name, removed.price)
        else:
            log.debug("Товар '%s' не найден во внутренней структуре", slug)
        log.debug("Было %d, стало %d товаров", before, self.product_count)
        return removed

    def get_product_slugs(self) -> set[str]:
        """Множество data-test-суффиксов товаров во внутренней структуре."""
        from browser import SauceDemoBrowser

        return {SauceDemoBrowser.product_name_to_slug(p.name) for p in self._products}

    def sync_website_cart(self, browser: SauceDemoBrowser) -> None:
        """Синхронизировать корзину на сайте с внутренней структурой.

        Удаляет из корзины на сайте товары, которых нет во внутренней структуре.

        Args:
            browser: Экземпляр SauceDemoBrowser с открытой страницей корзины.
        """
        cart_slugs = browser.get_cart_product_slugs()
        internal_slugs = self.get_product_slugs()

        log.debug("Синхронизация: сайт=%s, внутренняя=%s", cart_slugs, internal_slugs)

        for slug in cart_slugs:
            if slug not in internal_slugs:
                log.info("  Удаляю из корзины на сайте: %s", slug)
                browser.remove_from_cart(slug)

        log.info(
            "  Корзина синхронизирована: %d товаров",
            self.product_count,
        )

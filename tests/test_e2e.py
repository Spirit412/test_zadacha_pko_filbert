"""E2E-тесты: полный сценарий через классы SauceDemoBrowser и CartManager."""

from pathlib import Path

import pytest
from playwright.sync_api import Page

from browser import SauceDemoBrowser
from cart_manager import CartManager
from config import (
    BrowserConfig,
    CheckoutInfo,
    Credentials,
    ScenarioConfig,
)
from models import OrderData
from xlsx_writer import OrderReportWriter


def _make_config(headless: bool = True) -> ScenarioConfig:
    """Создать конфигурацию для тестов (headless по умолчанию)."""
    return ScenarioConfig(
        browser=BrowserConfig(headless=headless),
        credentials=Credentials(),
        checkout=CheckoutInfo(),
    )


@pytest.fixture(name="browser")
def fixture_browser() -> SauceDemoBrowser:
    """Запущенный и авторизованный браузер."""
    config = _make_config()
    with SauceDemoBrowser(config.browser, config.credentials) as b:
        b.login()
        yield b


class TestLogin:
    def test_successful_login(self, browser: SauceDemoBrowser) -> None:
        assert browser.page.locator('[data-test="inventory-container"]').is_visible()
        assert "/inventory.html" in browser.page.url


class TestAddToCart:
    def test_add_all_three_products(self, browser: SauceDemoBrowser) -> None:
        config = _make_config()
        browser.add_products_to_cart(config.products_to_add)
        badge = browser.page.locator('[data-test="shopping-cart-badge"]')
        assert badge.inner_text() == "3"

    def test_extract_product_info(self, browser: SauceDemoBrowser) -> None:
        config = _make_config()
        browser.add_products_to_cart(config.products_to_add)
        products = browser.extract_product_info(config.products_to_add)
        assert len(products) == 3
        for prod in products:
            assert prod.name
            assert prod.description
            assert prod.price.startswith("$")


class TestCartSync:
    def test_remove_product_matches_internal_state(self, browser: SauceDemoBrowser) -> None:
        config = _make_config()
        browser.add_products_to_cart(config.products_to_add)
        products = browser.extract_product_info(config.products_to_add)

        cart = CartManager(products)
        cart.remove_by_slug(config.product_to_remove)
        assert cart.product_count == 2

        browser.navigate_to_cart()
        cart.sync_website_cart(browser)

        final_slugs = browser.get_cart_product_slugs()
        assert set(final_slugs) == cart.get_product_slugs()
        assert config.product_to_remove not in final_slugs


class TestCheckout:
    @pytest.fixture(name="cart_ready")
    def fixture_cart_ready(self, browser: SauceDemoBrowser) -> SauceDemoBrowser:
        config = _make_config()
        browser.add_products_to_cart(config.products_to_add)
        products = browser.extract_product_info(config.products_to_add)
        cart = CartManager(products)
        cart.remove_by_slug(config.product_to_remove)
        browser.navigate_to_cart()
        cart.sync_website_cart(browser)
        return browser

    def test_fill_checkout_form(self, cart_ready: SauceDemoBrowser) -> None:
        cart_ready.proceed_to_checkout()
        cart_ready.fill_checkout_form(CheckoutInfo())
        assert "/checkout-step-two.html" in cart_ready.page.url

    def test_extract_order_info(self, cart_ready: SauceDemoBrowser) -> None:
        cart_ready.proceed_to_checkout()
        cart_ready.fill_checkout_form(CheckoutInfo())
        payment, shipping, price = cart_ready.extract_order_summary()
        assert payment.card_info.startswith("SauceCard")
        assert "Delivery" in shipping.delivery or "Free" in shipping.delivery
        assert price.tax.startswith("$")
        assert price.total.startswith("$")

    def test_finish_order(self, cart_ready: SauceDemoBrowser) -> None:
        cart_ready.proceed_to_checkout()
        cart_ready.fill_checkout_form(CheckoutInfo())
        cart_ready.complete_order()
        assert "/checkout-complete.html" in cart_ready.page.url
        assert cart_ready.page.locator('[data-test="checkout-complete-container"]').is_visible()


class TestFullScenario:
    def test_full_scenario(self, tmp_path: Path) -> None:
        config = _make_config()

        with SauceDemoBrowser(config.browser, config.credentials) as browser:
            browser.login()
            assert "/inventory.html" in browser.page.url

            browser.add_products_to_cart(config.products_to_add)
            products = browser.extract_product_info(config.products_to_add)
            assert len(products) == 3

            cart = CartManager(products)
            cart.remove_by_slug(config.product_to_remove)
            assert cart.product_count == 2

            browser.navigate_to_cart()
            cart.sync_website_cart(browser)
            final_slugs = browser.get_cart_product_slugs()
            assert set(final_slugs) == cart.get_product_slugs()

            browser.proceed_to_checkout()
            browser.fill_checkout_form(CheckoutInfo())
            assert "/checkout-step-two.html" in browser.page.url

            payment, shipping, price = browser.extract_order_summary()
            assert payment.card_info
            assert shipping.delivery
            assert price.tax.startswith("$")
            assert price.total.startswith("$")
            browser.complete_order()
            assert "/checkout-complete.html" in browser.page.url

            pdf_path = browser.download_order_pdf(tmp_path)
            assert pdf_path.exists()
            assert pdf_path.stat().st_size > 0

            order_data = OrderData(
                products=list(cart.products),
                payment=payment,
                shipping=shipping,
                price=price,
            )
            xlsx_path = tmp_path / "order.xlsx"
            OrderReportWriter().write(order_data, xlsx_path)
            assert xlsx_path.exists()
            assert xlsx_path.stat().st_size > 0

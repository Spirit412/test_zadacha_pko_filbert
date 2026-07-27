from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from playwright.sync_api import (
    Browser,
    BrowserContext,
    Page,
    Playwright,
    expect,
    sync_playwright,
)

from config import BrowserConfig, CheckoutInfo, Credentials
from logger import Logger
from models import PaymentInfo, PriceInfo, Product, ShippingInfo

log = Logger.get("browser")


class SauceDemoBrowser:
    """Обёртка над Playwright для saucedemo.com.

    Управляет жизненным циклом браузера (launch → context → page → close).
    Поддерживает контекстный менеджер (with SauceDemoBrowser(...) as browser:).

    Attributes:
        page: Текущая страница Playwright (доступна после start() / входа в with).
    """

    def __init__(self, config: BrowserConfig, credentials: Credentials) -> None:
        """Создать экземпляр без запуска браузера.

        Args:
            config: Параметры браузера (URL, headless, таймауты).
            credentials: Логин и пароль для saucedemo.com.
        """
        self._config = config
        self._credentials = credentials
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None
        self._page: Page | None = None

    # --- Управление жизненным циклом ---

    def __enter__(self) -> SauceDemoBrowser:
        """Контекстный менеджер: запустить браузер."""
        self.start()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: object,
    ) -> None:
        """Контекстный менеджер: закрыть браузер."""
        self.close()

    def start(self) -> None:
        """Запустить Playwright и Chromium, создать контекст и страницу."""
        log.debug("Запуск Chromium (headless=%s)", self._config.headless)
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch(headless=self._config.headless)
        self._context = self._browser.new_context(
            viewport={
                "width": self._config.viewport_width,
                "height": self._config.viewport_height,
            }
        )
        self._page = self._context.new_page()
        log.debug("Браузер запущен")

    def close(self) -> None:
        """Закрыть контекст, браузер и остановить Playwright."""
        if self._context:
            self._context.close()
        if self._browser:
            self._browser.close()
        if self._playwright:
            self._playwright.stop()
        log.debug("Браузер закрыт")

    @property
    def page(self) -> Page:
        """Текущая страница Playwright.

        Raises:
            RuntimeError: Если браузер не запущен.
        """
        if self._page is None:
            raise RuntimeError("Браузер не запущен. Вызовите start() или используйте with.")
        return self._page

    # --- Шаг 1: Авторизация ---

    def login(self) -> None:
        """Авторизоваться на saucedemo.com.

        Переходит на base_url, заполняет форму и ожидает страницу инвентаря.
        """
        page = self.page
        log.debug("Переход на %s", self._config.base_url)
        page.goto(self._config.base_url)

        log.debug("Заполнение логина: %s", self._credentials.username)
        page.locator('[data-test="username"]').fill(self._credentials.username)
        page.locator('[data-test="password"]').fill(self._credentials.password)
        page.locator('[data-test="login-button"]').click()

        expect(page.locator('[data-test="inventory-container"]')).to_be_visible(
            timeout=self._config.timeout_ms
        )
        log.debug("Авторизация успешна, URL: %s", page.url)

    # --- Шаг 2: Добавление товаров ---

    def add_products_to_cart(self, product_slugs: Sequence[str]) -> None:
        """Добавить товары в корзину по их data-test-суффиксам.

        Args:
            product_slugs: Список суффиксов вида 'sauce-labs-backpack'.
        """
        page = self.page
        for slug in product_slugs:
            add_selector = f'[data-test="add-to-cart-{slug}"]'
            remove_selector = f'[data-test="remove-{slug}"]'

            log.debug("Добавление в корзину: %s", slug)
            page.locator(add_selector).click()
            expect(page.locator(remove_selector)).to_be_visible(
                timeout=self._config.timeout_ms
            )
            log.debug("  Кнопка сменилась на Remove: %s", slug)

    # --- Шаг 3: Извлечение информации о товарах ---

    def extract_product_info(self, product_slugs: Sequence[str]) -> list[Product]:
        """Извлечь имя, описание и цену товаров со страницы инвентаря.

        Args:
            product_slugs: Список data-test-суффиксов интересующих товаров.

        Returns:
            Список моделей Product.
        """
        products: list[Product] = []
        page = self.page
        for slug in product_slugs:
            log.debug("Извлечение данных товара: %s", slug)
            button = page.locator(
                f'[data-test^="add-to-cart-{slug}"], [data-test^="remove-{slug}"]'
            ).first
            container = button.locator("xpath=ancestor::div[@data-test='inventory-item']")

            name = container.locator('[data-test="inventory-item-name"]').inner_text()
            desc = container.locator('[data-test="inventory-item-desc"]').inner_text()
            price = container.locator('[data-test="inventory-item-price"]').inner_text()

            log.debug("  name='%s'  price=%s", name, price)
            products.append(Product(name=name, description=desc, price=price))
        return products

    # --- Шаг 5: Переход в корзину ---

    def navigate_to_cart(self) -> None:
        """Перейти на страницу корзины."""
        log.debug("Клик по иконке корзины")
        self.page.locator('[data-test="shopping-cart-link"]').click()
        expect(self.page.locator('[data-test="cart-contents-container"]')).to_be_visible(
            timeout=self._config.timeout_ms
        )
        log.debug("Корзина открыта, URL: %s", self.page.url)

    # --- Шаг 6: Синхронизация корзины ---

    def remove_from_cart(self, product_slug: str) -> None:
        """Удалить один товар из корзины на сайте.

        Args:
            product_slug: data-test-суффикс товара для удаления.
        """
        selector = f'[data-test="remove-{product_slug}"]'
        log.debug("Удаление из корзины: %s", product_slug)
        self.page.locator(selector).click()
        expect(self.page.locator(selector)).not_to_be_visible(
            timeout=self._config.timeout_ms
        )
        log.debug("  Товар удалён: %s", product_slug)

    def get_cart_product_slugs(self) -> list[str]:
        """Получить список data-test-суффиксов товаров, лежащих в корзине."""
        items = self.page.locator('[data-test="inventory-item-name"]')
        count = items.count()
        slugs: list[str] = []
        for i in range(count):
            name = items.nth(i).inner_text()
            slugs.append(self.product_name_to_slug(name))
        log.debug("Товары в корзине (slugs): %s", slugs)
        return slugs

    # --- Шаг 7-8: Checkout и форма ---

    def proceed_to_checkout(self) -> None:
        """Нажать кнопку Checkout в корзине, перейти к форме."""
        log.debug("Нажатие Checkout")
        self.page.locator('[data-test="checkout"]').click()
        expect(self.page.locator('[data-test="checkout-info-container"]')).to_be_visible(
            timeout=self._config.timeout_ms
        )
        log.debug("Форма Checkout открыта, URL: %s", self.page.url)

    def fill_checkout_form(self, info: CheckoutInfo) -> None:
        """Заполнить форму 'Checkout: Your Information' и нажать Continue.

        Args:
            info: Данные для полей формы.
        """
        log.debug(
            "Заполнение формы: first_name='%s', last_name='%s', postal_code='%s'",
            info.first_name,
            info.last_name,
            info.postal_code,
        )
        page = self.page
        page.locator('[data-test="firstName"]').fill(info.first_name)
        page.locator('[data-test="lastName"]').fill(info.last_name)
        page.locator('[data-test="postalCode"]').fill(info.postal_code)
        page.locator('[data-test="continue"]').click()

        expect(page.locator('[data-test="checkout-summary-container"]')).to_be_visible(
            timeout=self._config.timeout_ms
        )
        log.debug("Checkout Overview открыт, URL: %s", page.url)

    # --- Шаг 9: Извлечение информации и завершение ---

    def extract_order_summary(self) -> tuple[PaymentInfo, ShippingInfo, PriceInfo]:
        """Извлечь платёж, доставку, налог и итог со страницы Overview.

        Returns:
            Кортеж (PaymentInfo, ShippingInfo, PriceInfo).
        """
        log.debug("Извлечение информации о заказе")
        page = self.page
        payment_value = page.locator('[data-test="payment-info-value"]').inner_text()
        shipping_value = page.locator('[data-test="shipping-info-value"]').inner_text()
        item_total = page.locator('[data-test="subtotal-label"]').inner_text()
        tax_value = page.locator('[data-test="tax-label"]').inner_text()
        total_value = page.locator('[data-test="total-label"]').inner_text()

        log.debug("  raw payment : %s", payment_value)
        log.debug("  raw shipping: %s", shipping_value)
        log.debug("  raw subtotal: %s", item_total)
        log.debug("  raw tax     : %s", tax_value)
        log.debug("  raw total   : %s", total_value)

        return (
            PaymentInfo(card_info=payment_value),
            ShippingInfo(delivery=shipping_value),
            PriceInfo(
                item_total=self.clean_price_label(item_total),
                tax=self.clean_price_label(tax_value),
                total=self.clean_price_label(total_value),
            ),
        )

    def complete_order(self) -> None:
        """Нажать Finish — завершить оформление заказа."""
        log.debug("Нажатие Finish")
        self.page.locator('[data-test="finish"]').click()
        expect(self.page.locator('[data-test="checkout-complete-container"]')).to_be_visible(
            timeout=self._config.timeout_ms
        )
        log.debug("Заказ завершён, URL: %s", self.page.url)

    # --- Шаг 10: PDF ---

    def download_order_pdf(self, output_dir: Path) -> Path:
        """Скачать PDF заказа со страницы Complete.

        Использует Playwright Download API — не отдельный HTTP-запрос.

        Args:
            output_dir: Директория для сохранения PDF.

        Returns:
            Путь к сохранённому PDF-файлу.
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        log.debug("Ожидание скачивания PDF...")

        with self.page.expect_download(timeout=self._config.timeout_ms) as download_info:
            self.page.get_by_text("Generate PDF order").click()

        download = download_info.value
        pdf_path = output_dir / download.suggested_filename
        download.save_as(str(pdf_path))
        log.debug("PDF сохранён: %s (%d байт)", pdf_path, pdf_path.stat().st_size)
        return pdf_path

    # --- Утилиты (статические) ---

    @staticmethod
    def product_name_to_slug(name: str) -> str:
        """Преобразовать имя товара в data-test-суффикс.

        Пример: 'Sauce Labs Backpack' -> 'sauce-labs-backpack'.
        """
        return name.lower().replace(" ", "-")

    @staticmethod
    def clean_price_label(label: str) -> str:
        """Очистить ценовую метку от префикса.

        Пример: 'Item total: $29.99' -> '$29.99'.
        """
        return label.split(": ")[-1] if ": " in label else label

#!/usr/bin/env python3
from __future__ import annotations

from datetime import datetime

from browser import SauceDemoBrowser
from cart_manager import CartManager
from config import ScenarioConfig
from logger import LogConfig, Logger
from models import OrderData
from xlsx_writer import OrderReportWriter


class ScenarioRunner:
    """Оркестратор полного сценария тестового задания.

    Атрибуты:
        config: Конфигурация сценария (товары, учётные данные, пути).

    Использование:
        config = ScenarioConfig()
        Logger(LogConfig(log_dir=config.output_dir)).setup()
        runner = ScenarioRunner(config)
        runner.run()
    """

    def __init__(self, config: ScenarioConfig) -> None:
        """Создать раннер с заданной конфигурацией.

        Args:
            config: Полная конфигурация сценария.
        """
        self._config = config
        self._log = Logger.get("runner")
        self._browser = SauceDemoBrowser(config.browser, config.credentials)
        self._report_writer = OrderReportWriter()

    def run(self) -> None:
        """Выполнить все 11 шагов сценария.

        Raises:
            Exception: Любая ошибка на любом шаге — с сохранением скриншота.
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        self._log.info("=" * 50)
        self._log.info("Тестовое задание «ООО ПКО Филберт»")
        self._log.info("Сайт: %s", self._config.browser.base_url)
        self._log.info("=" * 50)

        with self._browser:
            try:
                # Шаг 1: Авторизация
                self._log.info("[1/11] Авторизация...")
                self._browser.login()
                self._log.info("  ✓ Успешный вход: '%s'", self._config.credentials.username)

                # Шаг 2: Добавление товаров в корзину
                self._log.info("[2/11] Добавление товаров в корзину...")
                self._browser.add_products_to_cart(self._config.products_to_add)
                self._log.info("  ✓ Добавлено товаров: %d", len(self._config.products_to_add))

                # Шаг 3: Извлечение информации о товарах → внутренняя структура
                self._log.info("[3/11] Извлечение информации о товарах...")
                products = self._browser.extract_product_info(self._config.products_to_add)
                cart = CartManager(products)
                for product in cart.products:
                    self._log.info("  • %s — %s", product.name, product.price)
                self._log.debug(
                    "Внутренняя структура (CartManager): %d товаров в памяти",
                    cart.product_count,
                )

                # Шаг 4: Удаление товара из внутренней структуры
                self._log.info(
                    "[4/11] Удаление товара '%s' из внутренней структуры...",
                    self._config.product_to_remove,
                )
                cart.remove_by_slug(self._config.product_to_remove)
                self._log.info(
                    "  ✓ Осталось товаров во внутренней структуре: %d",
                    cart.product_count,
                )
                for product in cart.products:
                    self._log.info("  • %s — %s", product.name, product.price)

                # Шаг 5: Переход в корзину
                self._log.info("[5/11] Переход в корзину...")
                self._browser.navigate_to_cart()
                self._log.info("  ✓ Корзина открыта")

                # Шаг 6: Синхронизация корзины
                self._log.info("[6/11] Синхронизация корзины...")
                cart.sync_website_cart(self._browser)

                # Шаг 7: Checkout
                self._log.info("[7/11] Checkout...")
                self._browser.proceed_to_checkout()
                self._log.info("  ✓ Переход к оформлению")

                # Шаг 8: Заполнение формы
                self._log.info("[8/11] Заполнение формы...")
                self._browser.fill_checkout_form(self._config.checkout)
                self._log.info(
                    "  ✓ Форма заполнена: %s / %s / %s",
                    self._config.checkout.first_name,
                    self._config.checkout.last_name,
                    self._config.checkout.postal_code,
                )

                # Шаг 9: Извлечение информации о заказе + Finish
                self._log.info("[9/11] Извлечение информации о заказе...")
                payment, shipping, price = self._browser.extract_order_summary()
                self._log.info("  • Payment : %s", payment.card_info)
                self._log.info("  • Shipping: %s", shipping.delivery)
                self._log.info("  • Tax     : %s", price.tax)
                self._log.info("  • Total   : %s", price.total)

                self._browser.complete_order()
                self._log.info("  ✓ Finish — заказ оформлен")

                # Шаг 10: Скачивание PDF
                self._log.info("[10/11] Скачивание PDF...")
                pdf_raw = self._browser.download_order_pdf(self._config.output_dir)
                pdf_final = self._config.output_dir / f"order_{timestamp}.pdf"
                pdf_raw.rename(pdf_final)
                self._log.info("  ✓ PDF сохранён: %s", pdf_final)

                # Шаг 11: Сохранение XLSX
                self._log.info("[11/11] Сохранение XLSX...")
                order_data = OrderData(
                    products=list(cart.products),
                    payment=payment,
                    shipping=shipping,
                    price=price,
                )
                xlsx_path = self._config.output_dir / f"order_{timestamp}.xlsx"
                self._report_writer.write(order_data, xlsx_path)
                self._log.info("  ✓ XLSX сохранён: %s", xlsx_path)

                self._log.info("=" * 50)
                self._log.info("Сценарий выполнен успешно!")
                self._log.info("PDF:  %s", pdf_final)
                self._log.info("XLSX: %s", xlsx_path)
                self._log.info("=" * 50)

            except Exception:
                self._log.exception("Критическая ошибка при выполнении сценария")
                self._save_error_screenshot(timestamp)
                raise

    def _save_error_screenshot(self, timestamp: str) -> None:
        """Сохранить скриншот при ошибке."""
        screenshot_path = self._config.output_dir / f"error_{timestamp}.png"
        self._config.output_dir.mkdir(parents=True, exist_ok=True)
        try:
            self._browser.page.screenshot(path=str(screenshot_path))
            self._log.error("Скриншот ошибки: %s", screenshot_path)
        except Exception:
            self._log.warning("Не удалось сохранить скриншот (браузер уже закрыт?)")


# --- Точка входа ---

def main() -> None:
    """Точка входа: настроить логирование и запустить сценарий."""
    scenario_config = ScenarioConfig()
    Logger(LogConfig(log_dir=scenario_config.output_dir)).setup()
    runner = ScenarioRunner(scenario_config)
    runner.run()


if __name__ == "__main__":
    main()

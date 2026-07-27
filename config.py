from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Credentials:
    """Учётные данные для авторизации на saucedemo.com."""

    username: str = "standard_user"
    password: str = "secret_sauce"


@dataclass(frozen=True)
class CheckoutInfo:
    """Данные для заполнения формы Checkout (шаг 8)."""

    first_name: str = "Test"
    last_name: str = "User"
    postal_code: str = "12345"


@dataclass(frozen=True)
class BrowserConfig:
    """Параметры запуска браузера Playwright."""

    base_url: str = "https://www.saucedemo.com"
    headless: bool = False
    timeout_ms: int = 30_000
    viewport_width: int = 1280
    viewport_height: int = 720


@dataclass(frozen=True)
class ScenarioConfig:
    """Полная конфигурация одного прогона сценария."""

    browser: BrowserConfig = field(default_factory=BrowserConfig)
    credentials: Credentials = field(default_factory=Credentials)
    checkout: CheckoutInfo = field(default_factory=CheckoutInfo)

    # Товары для добавления в корзину (data-test-суффиксы)
    products_to_add: tuple[str, ...] = (
        "sauce-labs-backpack",
        "sauce-labs-bike-light",
        "sauce-labs-bolt-t-shirt",
    )

    # Товар, удаляемый на шаге 4
    product_to_remove: str = "sauce-labs-bike-light"

    # Директория для артефактов (PDF, XLSX, логи)
    output_dir: Path = field(default_factory=lambda: Path("output"))

# Тестовое задание «ООО ПКО Филберт»

Автоматизация сценария на [saucedemo.com](https://www.saucedemo.com) — публичном тестовом полигоне Sauce Labs.

---

## Описание задачи

Реализовать end-to-end сценарий из 11 шагов:

| Шаг | Действие |
|-----|----------|
| 1 | Авторизация (`standard_user` / `secret_sauce`) |
| 2 | Добавить 3 товара в корзину |
| 3 | Считать информацию о товарах (наименование, описание, цена) во внутреннюю структуру |
| 4 | Удалить один товар из внутренней структуры (не трогая сайт) |
| 5 | Перейти в корзину |
| 6 | Синхронизировать корзину на сайте с внутренней структурой (удалить лишнее) |
| 7 | Нажать Checkout |
| 8 | Заполнить форму (First Name, Last Name, Postal Code) |
| 9 | Извлечь Payment Information, Shipping Information, Tax; нажать Finish |
| 10 | Скачать PDF заказа |
| 11 | Сохранить итоговые данные в XLSX (товары + платёж + доставка + налог + total) |

---

## Анализ сайта

Сайт [saucedemo.com](https://www.saucedemo.com) — **React SPA без SSR**. Определено по следующим признакам в исходном HTML:

1. `<div id="root"></div>` — классическая точка монтирования React (`createRoot()`)
2. `<noscript>You need to enable JavaScript to run this app.</noscript>` — прямое указание на client-side rendering
3. `<script type="module" src="/assets/index-XyuNVFOR.js">` — единственный entry-point бандл с хешем в имени (типично для Vite/Rollup)
4. `<link rel="stylesheet" href="/assets/index-Co7SA-g_.css">` — единственный CSS-бандл с хешем
5. `<body>` не содержит серверного контента — ни ссылок, ни форм, ни текста

**Вывод:** серверный рендеринг отсутствует, весь DOM создаётся на клиенте. `requests`/`httpx`/`curl` бесполезны — нужен полноценный браузерный движок.

**Защита от парсинга:** отсутствует. Это публичный тестовый сайт Sauce Labs, специально созданный для автоматизации тестирования. Никаких капч, WAF, rate-limit'ов.

---

## Архитектура решения

### Поток данных

```mermaid
flowchart LR
    A[Сайт saucedemo.com] -->|Playwright| B[SauceDemoBrowser]
    B -->|list~Product~| C[CartManager]
    C -->|синхронизация| B
    B -->|PaymentInfo, ShippingInfo, PriceInfo| D[ScenarioRunner]
    C -->|list~Product~| D
    D -->|OrderData| E[OrderReportWriter]
    E -->|XLSX| F[output/order_*.xlsx]
    B -->|PDF| G[output/order_*.pdf]
```

### Структура проекта

```
test_zadacha_pko_filbert/
├── main.py              # ScenarioRunner — оркестрация 11 шагов
├── browser.py           # SauceDemoBrowser — весь Playwright
├── cart_manager.py      # CartManager — внутренний список товаров
├── models.py            # Pydantic: Product, PaymentInfo, ShippingInfo, PriceInfo, OrderData
├── config.py            # Dataclass: BrowserConfig, Credentials, CheckoutInfo, ScenarioConfig
├── logger.py            # Logger + LogConfig
├── xlsx_writer.py       # OrderReportWriter — генерация XLSX
├── run.sh               # CLI-утилита: init, run, test, test-unit, test-e2e, clean, lint
├── requirements.txt     # playwright, pydantic, openpyxl, pytest, pytest-playwright
├── tests/
│   ├── test_utils.py        # 11 тестов: product_name_to_slug, clean_price_label
│   ├── test_models.py       # 13 тестов: Pydantic-модели
│   ├── test_xlsx_writer.py  #  7 тестов: OrderReportWriter
│   └── test_e2e.py          #  8 тестов: полный сценарий
└── output/              # Артефакты (.pdf, .xlsx, .log)
```

---

### Тестирование: только E2E vs unit + E2E

**Только E2E:** медленно (~12 секунд), не ловит регрессии в Pure-логике.

**Unit + E2E:** быстро (~0.5 секунд unit), изолированно тестирует модели, утилиты и генерацию XLSX. E2E проверяет интеграцию с реальным сайтом.

**Решение: оба.** 31 unit-тест (мгновенные) + 8 E2E (полный браузер).

---

## Запуск

### Linux / macOS / WSL / Git Bash

```bash
# Первый запуск — установка всего
./run.sh init

# Запуск сценария
./run.sh run

# Тесты
./run.sh test        # все
./run.sh test-unit   # только unit (без браузера, быстро)
./run.sh test-e2e    # только E2E

# Очистка артефактов
./run.sh clean
```

### Windows (cmd / PowerShell)

```batch
REM Первый запуск — установка всего
run.bat init

REM Запуск сценария
run.bat run

REM Тесты
run.bat test        # все
run.bat test-unit   # только unit (без браузера, быстро)
run.bat test-e2e    # только E2E

REM Очистка артефактов
run.bat clean
```

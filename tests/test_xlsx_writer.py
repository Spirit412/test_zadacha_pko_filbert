"""Юнит-тесты генерации XLSX через OrderReportWriter."""

import tempfile
from pathlib import Path

from openpyxl import load_workbook

from models import OrderData, PaymentInfo, PriceInfo, Product, ShippingInfo
from xlsx_writer import OrderReportWriter


def _sample_order() -> OrderData:
    """Создать тестовый заказ с двумя товарами."""
    return OrderData(
        products=[
            Product(
                name="Sauce Labs Backpack",
                description="carry.allTheThings() with the sleek, streamlined Sly Pack.",
                price="$29.99",
            ),
            Product(
                name="Sauce Labs Bolt T-Shirt",
                description="Get your testing superhero on!",
                price="$15.99",
            ),
        ],
        payment=PaymentInfo(card_info="SauceCard #31337"),
        shipping=ShippingInfo(delivery="Free Pony Express Delivery!"),
        price=PriceInfo(item_total="$45.98", tax="$3.68", total="$49.66"),
    )


class TestOrderReportWriter:
    """Тесты класса OrderReportWriter."""

    def test_creates_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.xlsx"
            OrderReportWriter().write(_sample_order(), path)
            assert path.exists()
            assert path.stat().st_size > 0
            wb = load_workbook(str(path))
            assert wb.sheetnames == ["Товары", "Информация о заказе"]

    def test_products_sheet_content(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.xlsx"
            OrderReportWriter().write(_sample_order(), path)
            wb = load_workbook(str(path))
            ws = wb["Товары"]
            rows = list(ws.iter_rows(values_only=True))
            assert rows[0] == ("Наименование", "Описание", "Цена")
            assert rows[1][0] == "Sauce Labs Backpack"
            assert rows[1][2] == "$29.99"
            assert rows[2][0] == "Sauce Labs Bolt T-Shirt"
            assert rows[2][2] == "$15.99"

    def test_order_info_sheet_content(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.xlsx"
            OrderReportWriter().write(_sample_order(), path)
            wb = load_workbook(str(path))
            ws = wb["Информация о заказе"]
            rows = list(ws.iter_rows(values_only=True))
            assert rows[0] == ("Параметр", "Значение")
            data = {row[0]: row[1] for row in rows[1:] if row[0] and row[1]}
            assert "SauceCard #31337" in data.values()
            assert "Free Pony Express Delivery!" in data.values()
            assert "$45.98" in data.values()
            assert "$3.68" in data.values()
            assert "$49.66" in data.values()

    def test_header_styled(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.xlsx"
            OrderReportWriter().write(_sample_order(), path)
            wb = load_workbook(str(path))
            for sheet_name in ["Товары", "Информация о заказе"]:
                ws = wb[sheet_name]
                cell = ws.cell(row=1, column=1)
                assert cell.font.bold is True
                assert cell.fill.start_color.rgb in ("004472C4", "4472C4")

    def test_empty_products(self) -> None:
        order = _sample_order()
        order.products = []
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.xlsx"
            OrderReportWriter().write(order, path)
            wb = load_workbook(str(path))
            ws = wb["Товары"]
            rows = list(ws.iter_rows(values_only=True))
            assert len(rows) == 1
            assert rows[0] == ("Наименование", "Описание", "Цена")

    def test_creates_parent_dirs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sub" / "deep" / "test.xlsx"
            OrderReportWriter().write(_sample_order(), path)
            assert path.exists()

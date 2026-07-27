from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from models import OrderData


class OrderReportWriter:
    """Записывает OrderData в XLSX-файл с форматированием.

    Использование:
        writer = OrderReportWriter()
        writer.write(order_data, Path("output/report.xlsx"))

    Все стили — атрибуты класса для лёгкого переопределения.
    """

    # --- Стили (переопределяемые атрибуты класса) ---

    HEADER_FONT: Font = Font(name="Calibri", bold=True, size=12, color="FFFFFF")
    HEADER_FILL: PatternFill = PatternFill(
        start_color="4472C4", end_color="4472C4", fill_type="solid"
    )
    CELL_FONT: Font = Font(name="Calibri", size=11)
    CELL_ALIGNMENT: Alignment = Alignment(horizontal="left", vertical="center")
    HEADER_ALIGNMENT: Alignment = Alignment(horizontal="center", vertical="center")
    THIN_BORDER: Border = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )

    _PRODUCTS_SHEET: str = "Товары"
    _ORDER_INFO_SHEET: str = "Информация о заказе"
    _PRODUCT_HEADERS: tuple[str, str, str] = ("Наименование", "Описание", "Цена")

    def write(self, order: OrderData, path: Path) -> None:
        """Записать данные заказа в XLSX-файл.

        Args:
            order: Полная модель заказа (товары + платёж + доставка + цены).
            path: Путь для сохранения файла. Родительские директории создаются.
        """
        path.parent.mkdir(parents=True, exist_ok=True)

        workbook = Workbook()

        self._write_products_sheet(workbook, order)
        self._write_order_info_sheet(workbook, order)

        workbook.save(str(path))

    # --- Приватные методы ---

    def _write_products_sheet(self, workbook: Workbook, order: OrderData) -> None:
        """Заполнить лист «Товары»."""
        sheet = workbook.active
        sheet.title = self._PRODUCTS_SHEET

        # Заголовки
        for col_idx, header in enumerate(self._PRODUCT_HEADERS, start=1):
            cell = sheet.cell(row=1, column=col_idx, value=header)
            self._apply_header_style(cell)

        # Данные
        for row_idx, product in enumerate(order.products, start=2):
            sheet.cell(row=row_idx, column=1, value=product.name)
            sheet.cell(row=row_idx, column=2, value=product.description)
            sheet.cell(row=row_idx, column=3, value=product.price)
            for col_idx in range(1, 4):
                self._apply_cell_style(sheet.cell(row=row_idx, column=col_idx))

        self._auto_width(sheet, len(self._PRODUCT_HEADERS))

    def _write_order_info_sheet(self, workbook: Workbook, order: OrderData) -> None:
        """Заполнить лист «Информация о заказе»."""
        sheet = workbook.create_sheet(self._ORDER_INFO_SHEET)

        headers = ("Параметр", "Значение")
        for col_idx, header in enumerate(headers, start=1):
            cell = sheet.cell(row=1, column=col_idx, value=header)
            self._apply_header_style(cell)

        rows = (
            ("Платёжная информация (Payment Information)", order.payment.card_info),
            ("Информация о доставке (Shipping Information)", order.shipping.delivery),
            ("Стоимость товаров (Item total)", order.price.item_total),
            ("Размер налога (Tax)", order.price.tax),
            ("Итоговая стоимость (Total)", order.price.total),
        )

        for row_idx, (param, value) in enumerate(rows, start=2):
            sheet.cell(row=row_idx, column=1, value=param)
            sheet.cell(row=row_idx, column=2, value=value)
            for col_idx in range(1, 3):
                self._apply_cell_style(sheet.cell(row=row_idx, column=col_idx))

        self._auto_width(sheet, len(headers))

    # --- Стилизация ---

    def _apply_header_style(self, cell) -> None:
        """Применить стиль заголовка к ячейке."""
        cell.font = self.HEADER_FONT
        cell.fill = self.HEADER_FILL
        cell.alignment = self.HEADER_ALIGNMENT
        cell.border = self.THIN_BORDER

    def _apply_cell_style(self, cell) -> None:
        """Применить стиль данных к ячейке."""
        cell.font = self.CELL_FONT
        cell.alignment = self.CELL_ALIGNMENT
        cell.border = self.THIN_BORDER

    @staticmethod
    def _auto_width(sheet, column_count: int, max_width: int = 50) -> None:
        """Автоподбор ширины столбцов."""
        for col_idx in range(1, column_count + 1):
            letter = get_column_letter(col_idx)
            max_len = 0
            for cell in sheet[letter]:
                if cell.value:
                    max_len = max(max_len, len(str(cell.value)))
            sheet.column_dimensions[letter].width = min(max_len + 4, max_width)

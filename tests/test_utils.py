"""Юнит-тесты статических методов SauceDemoBrowser."""

import pytest
from browser import SauceDemoBrowser


class TestProductNameToSlug:
    """Преобразование имени товара в data-test-суффикс."""

    def test_standard_name(self) -> None:
        assert SauceDemoBrowser.product_name_to_slug("Sauce Labs Backpack") == "sauce-labs-backpack"

    def test_single_word(self) -> None:
        assert SauceDemoBrowser.product_name_to_slug("Backpack") == "backpack"

    def test_multiple_spaces(self) -> None:
        assert SauceDemoBrowser.product_name_to_slug("Sauce  Labs   Backpack") == "sauce--labs---backpack"

    def test_already_lowercase(self) -> None:
        assert SauceDemoBrowser.product_name_to_slug("sauce-labs-bike-light") == "sauce-labs-bike-light"

    def test_mixed_case(self) -> None:
        assert SauceDemoBrowser.product_name_to_slug("Sauce LABS Bolt T-SHIRT") == "sauce-labs-bolt-t-shirt"


class TestCleanPriceLabel:
    """Очистка ценовых меток."""

    def test_item_total(self) -> None:
        assert SauceDemoBrowser.clean_price_label("Item total: $29.99") == "$29.99"

    def test_tax(self) -> None:
        assert SauceDemoBrowser.clean_price_label("Tax: $3.20") == "$3.20"

    def test_total(self) -> None:
        assert SauceDemoBrowser.clean_price_label("Total: $49.66") == "$49.66"

    def test_no_colon_unchanged(self) -> None:
        assert SauceDemoBrowser.clean_price_label("$29.99") == "$29.99"

    def test_colon_without_dollar(self) -> None:
        assert SauceDemoBrowser.clean_price_label("Tax: 3.68") == "3.68"

    def test_empty_string(self) -> None:
        assert SauceDemoBrowser.clean_price_label("") == ""

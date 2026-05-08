"""
Test cases for macs_refurb_bot.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from unittest.mock import Mock, patch
import json


# Test fixtures
SAMPLE_HTML_WITH_STUDIO = """
<html><body>
<script>window.REFURB_GRID_BOOTSTRAP = {"tiles": [
  {"filters": {"dimensions": {"refurbClearModel": "macstudio", "tsMemorySize": "64gb", "dimensionCapacity": "2tb"}},
   "price": {"priceCurrency": "EUR", "currentPrice": {"raw_amount": "1999.00"}},
   "title": "Mac Studio M2 Max"},
  {"filters": {"dimensions": {"refurbClearModel": "macbookpro", "tsMemorySize": "64gb", "dimensionCapacity": "512gb"}},
   "price": {"priceCurrency": "EUR", "currentPrice": {"raw_amount": "2499.00"}},
   "title": "MacBook Pro 14 inch"}
]};
</script>
Some text with studio keyword
</body></html>
"""

SAMPLE_HTML_NO_STUDIO = """
<html><body>
<script>window.REFURB_GRID_BOOTSTRAP = {"tiles": [
  {"filters": {"dimensions": {"refurbClearModel": "macbookpro", "tsMemorySize": "16gb", "dimensionCapacity": "256gb"}},
   "price": {"priceCurrency": "EUR", "currentPrice": {"raw_amount": "999.00"}},
   "title": "MacBook Air"}
]};
</script>
</body></html>
"""

SAMPLE_HTML_MACBOOKPRO_ONLY = """
<html><body>
<script>window.REFURB_GRID_BOOTSTRAP = {"tiles": [
  {"filters": {"dimensions": {"refurbClearModel": "macbookpro", "tsMemorySize": "64gb", "dimensionCapacity": "2tb"}},
   "price": {"priceCurrency": "USD", "currentPrice": {"raw_amount": "3499.00"}},
   "title": "MacBook Pro 16 inch M3 Max"}
]};
</script>
Some text with macbook-pro keyword
</body></html>
"""

SAMPLE_HTML_EMPTY_GRID = """
<html><body>
<script>window.REFURB_GRID_BOOTSTRAP = {"tiles": []};
</script>
</body></html>
"""

SAMPLE_HTML_NO_BOOTSTRAP = "<html><body>No bootstrap here</body></html>"


# Import functions to test
from macs_refurb_bot import (
    get_products_with_ram,
    fetch_page,
    COUNTRIES,
    DEFAULT_COUNTRY,
    KEYWORD_CHOICES
)


class TestConstants:
    """Test that constants are properly defined."""

    def test_countries_list_not_empty(self):
        assert len(COUNTRIES) > 0

    def test_countries_have_required_fields(self):
        for country in COUNTRIES:
            assert 'code' in country
            assert 'name' in country
            assert 'url_path' in country

    def test_default_country_is_valid(self):
        assert DEFAULT_COUNTRY in [c['code'] for c in COUNTRIES]

    def test_keyword_choices_contains_expected(self):
        assert 'studio' in KEYWORD_CHOICES
        assert 'macbook-pro' in KEYWORD_CHOICES


class TestGetProductsWithRam:
    """Test product extraction from HTML."""

    def test_extract_products_with_min_ram_64gb(self):
        products = get_products_with_ram(SAMPLE_HTML_WITH_STUDIO, min_ram_gb=64)
        assert products is not None
        assert len(products) == 2  # both have 64gb

    def test_extract_products_with_min_ram_128gb(self):
        products = get_products_with_ram(SAMPLE_HTML_WITH_STUDIO, min_ram_gb=128)
        # Should return None or empty list
        assert products is None or len(products) == 0

    def test_filter_by_keyword_studio(self):
        products = get_products_with_ram(SAMPLE_HTML_WITH_STUDIO, min_ram_gb=64, keyword_filter='studio')
        assert len(products) == 1
        assert products[0]['model'] == 'macstudio'

    def test_filter_by_keyword_macbook_pro(self):
        products = get_products_with_ram(SAMPLE_HTML_WITH_STUDIO, min_ram_gb=64, keyword_filter='macbook-pro')
        assert len(products) == 1
        assert products[0]['model'] == 'macbookpro'

    def test_no_matching_products_returns_none(self):
        products = get_products_with_ram(SAMPLE_HTML_NO_STUDIO, min_ram_gb=64)
        assert products is None or len(products) == 0

    def test_empty_tiles_returns_none(self):
        products = get_products_with_ram(SAMPLE_HTML_EMPTY_GRID, min_ram_gb=64)
        assert products is None

    def test_no_bootstrap_returns_none(self):
        products = get_products_with_ram(SAMPLE_HTML_NO_BOOTSTRAP, min_ram_gb=64)
        assert products is None


class TestFetchPage:
    """Test fetch_page function."""

    @patch('macs_refurb_bot.requests.get')
    def test_successful_fetch(self, mock_get):
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = '<html>test</html>'
        mock_get.return_value = mock_response

        result = fetch_page('https://example.com')
        assert result == '<html>test</html>'

    @patch('macs_refurb_bot.requests.get')
    def test_failed_fetch(self, mock_get):
        mock_response = Mock()
        mock_response.status_code = 404
        mock_get.return_value = mock_response

        result = fetch_page('https://example.com')
        assert result is None


class TestKeywordMatching:
    """Test keyword matching logic."""

    def test_studio_keyword_found(self):
        content = SAMPLE_HTML_WITH_STUDIO
        page_text = content.lower()
        keywords = ['studio']
        matched = [kw for kw in keywords if kw.lower() in page_text]
        assert 'studio' in matched

    def test_macbook_pro_keyword_found(self):
        content = SAMPLE_HTML_MACBOOKPRO_ONLY
        page_text = content.lower()
        keywords = ['macbook-pro']
        matched = [kw for kw in keywords if kw.lower() in page_text]
        assert 'macbook-pro' in matched

    def test_multiple_keywords_both_match(self):
        content = """
        <html><body>
        Some text with studio keyword
        Some text with macbook-pro keyword
        </body></html>
        """
        page_text = content.lower()
        keywords = ['studio', 'macbook-pro']
        matched = [kw for kw in keywords if kw.lower() in page_text]
        assert len(matched) == 2


class TestProductPriceExtraction:
    """Test price extraction from product data."""

    def test_price_extraction_eur(self):
        products = get_products_with_ram(SAMPLE_HTML_WITH_STUDIO, min_ram_gb=64)
        studio_product = next(p for p in products if p['model'] == 'macstudio')
        assert 'EUR' in studio_product['price']
        assert '1999.00' in studio_product['price']

    def test_price_extraction_usd(self):
        products = get_products_with_ram(SAMPLE_HTML_MACBOOKPRO_ONLY, min_ram_gb=64)
        assert 'USD' in products[0]['price']
        assert '3499.00' in products[0]['price']


class TestProductFields:
    """Test that all required product fields are present."""

    def test_product_has_all_fields(self):
        products = get_products_with_ram(SAMPLE_HTML_WITH_STUDIO, min_ram_gb=64)
        product = products[0]

        required_fields = ['model', 'ram', 'capacity', 'year', 'title', 'price']
        for field in required_fields:
            assert field in product, f"Missing field: {field}"

    def test_model_values(self):
        products = get_products_with_ram(SAMPLE_HTML_WITH_STUDIO, min_ram_gb=64)
        models = [p['model'] for p in products]
        assert 'macstudio' in models
        assert 'macbookpro' in models


class TestRamFiltering:
    """Test that RAM filtering works correctly."""

    def test_64gb_filter_includes_64gb(self):
        products = get_products_with_ram(SAMPLE_HTML_WITH_STUDIO, min_ram_gb=64)
        for p in products:
            ram_val = int(p['ram'].replace('gb', ''))
            assert ram_val >= 64

    def test_128gb_filter_excludes_64gb(self):
        products = get_products_with_ram(SAMPLE_HTML_WITH_STUDIO, min_ram_gb=128)
        if products:
            for p in products:
                ram_val = int(p['ram'].replace('gb', ''))
                assert ram_val >= 128


def run_tests():
    """Run all tests and print results."""
    import traceback

    test_classes = [
        TestConstants,
        TestGetProductsWithRam,
        TestFetchPage,
        TestKeywordMatching,
        TestProductPriceExtraction,
        TestProductFields,
        TestRamFiltering,
    ]

    total = 0
    passed = 0
    failed = 0
    failures = []

    for test_class in test_classes:
        instance = test_class()
        class_passed = 0
        class_failed = 0

        for method_name in dir(instance):
            if method_name.startswith('test_'):
                total += 1
                try:
                    getattr(instance, method_name)()
                    passed += 1
                    class_passed += 1
                    print(f"  ✓ {method_name}")
                except Exception as e:
                    failed += 1
                    class_failed += 1
                    failures.append(f"{test_class.__name__}.{method_name}: {str(e)}")
                    print(f"  ✗ {method_name}: {str(e)[:60]}")

        print(f"\n{test_class.__name__}: {class_passed} passed, {class_failed} failed")

    print(f"\n{'='*50}")
    print(f"Total: {total} tests")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")

    if failures:
        print(f"\nFailures:")
        for f in failures:
            print(f"  - {f}")


if __name__ == '__main__':
    run_tests()
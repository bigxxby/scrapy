"""
Alkoteka.com Spider - Scrapes product data from the Alkoteka online store.

This spider:
1. Reads category URLs from urls.txt or START_URLS constant.
2. Fetches product listings via the Alkoteka REST API.
3. For each product, fetches detailed information.
4. Outputs structured data matching the required format.

Usage:
    scrapy crawl alkoteka -O result.json

Region is configured via ALKOTEKA_CITY_UUID in settings.py (default: Krasnodar).
"""

import json
import logging
import math
import os
import time
from urllib.parse import urlencode

import scrapy

from alkoteka.items import AlkotekaProductItem

logger = logging.getLogger(__name__)


class AlkotekaSpider(scrapy.Spider):
    """
    Spider for scraping product data from alkoteka.com.

    Attributes:
        name: Spider identifier used in `scrapy crawl` command.
        allowed_domains: Restricts crawling to alkoteka.com.
        BASE_API_URL: Base URL for the Alkoteka REST API.
        PER_PAGE: Number of products per API page request.
    """

    name = "alkoteka"
    allowed_domains = ["alkoteka.com"]

    BASE_API_URL = "https://alkoteka.com/web-api/v1"
    PER_PAGE = 20

    # Fallback list of category URLs (used if urls.txt is not found)
    START_URLS = [
        "https://alkoteka.com/catalog/slaboalkogolnye-napitki-2",
        "https://alkoteka.com/catalog/vino",
        "https://alkoteka.com/catalog/krepkiy-alkogol",
    ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.category_slugs = self._load_category_slugs()

    def _load_category_slugs(self):
        """
        Load category slugs from urls.txt file or fall back to START_URLS.

        Returns:
            list[str]: Category slug strings extracted from URLs.
        """
        urls_file = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            "urls.txt",
        )

        urls = []
        if os.path.exists(urls_file):
            with open(urls_file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#"):
                        urls.append(line)
            logger.info("Loaded %d URLs from %s", len(urls), urls_file)
        else:
            urls = self.START_URLS
            logger.info(
                "urls.txt not found. Using START_URLS (%d URLs)", len(urls)
            )

        slugs = []
        for url in urls:
            # Extract slug from URL like https://alkoteka.com/catalog/vino
            parts = url.rstrip("/").split("/")
            if "catalog" in parts:
                idx = parts.index("catalog")
                if idx + 1 < len(parts):
                    slugs.append(parts[idx + 1])
                    continue
            # Fallback: use last part of URL
            slugs.append(parts[-1])

        logger.info("Category slugs to scrape: %s", slugs)
        return slugs

    async def start(self):
        """
        Generate initial requests - one per category.

        For each category, requests the first page of products
        from the Alkoteka API.
        """
        for slug in self.category_slugs:
            url = self._build_product_list_url(slug, page=1)
            yield scrapy.Request(
                url=url,
                callback=self.parse_product_list,
                meta={"category_slug": slug, "page": 1},
                dont_filter=True,
            )

    def parse_product_list(self, response):
        """
        Parse a page of product listing results from the API.

        Extracts product slugs and generates detail page requests.
        Handles pagination by requesting subsequent pages.

        Args:
            response: Scrapy Response containing JSON API data.

        Yields:
            scrapy.Request: Requests for product detail pages.
            scrapy.Request: Request for next page if available.
        """
        try:
            data = json.loads(response.text)
        except json.JSONDecodeError:
            logger.error("Failed to parse JSON from %s", response.url)
            return

        if not data.get("success"):
            logger.error(
                "API error for %s: %s",
                response.url,
                data.get("error", "Unknown error"),
            )
            return

        meta = data.get("meta", {})
        results = data.get("results", [])
        category_slug = response.meta["category_slug"]
        current_page = response.meta["page"]

        total = meta.get("total", 0)
        logger.info(
            "Category '%s' page %d: got %d products (total: %d)",
            category_slug,
            current_page,
            len(results),
            total,
        )

        # Request detail page for each product
        for product in results:
            product_slug = product.get("slug", "")
            if not product_slug:
                continue

            detail_url = f"{self.BASE_API_URL}/product/{product_slug}"
            yield scrapy.Request(
                url=detail_url,
                callback=self.parse_product_detail,
                meta={
                    "listing_data": product,
                    "category_slug": category_slug,
                },
                dont_filter=True,
            )

        # Pagination: request next page if available
        if meta.get("has_more_pages", False):
            next_page = current_page + 1
            next_url = self._build_product_list_url(
                category_slug, page=next_page
            )
            yield scrapy.Request(
                url=next_url,
                callback=self.parse_product_list,
                meta={"category_slug": category_slug, "page": next_page},
                dont_filter=True,
            )

    def parse_product_detail(self, response):
        """
        Parse product detail page from the API and yield structured item.

        Combines listing data with detail data to create the full
        product item matching the required output format.

        Args:
            response: Scrapy Response containing JSON product detail.

        Yields:
            AlkotekaProductItem: Structured product data.
        """
        try:
            data = json.loads(response.text)
        except json.JSONDecodeError:
            logger.error("Failed to parse JSON from %s", response.url)
            return

        if not data.get("success"):
            logger.warning(
                "API error for product detail %s: %s",
                response.url,
                data.get("error", "Unknown"),
            )
            return

        product = data.get("results", {})
        listing_data = response.meta.get("listing_data", {})

        yield self._build_item(product, listing_data)

    def _build_item(self, product, listing_data):
        """
        Build an AlkotekaProductItem from API response data.

        Args:
            product: Product detail data from the API.
            listing_data: Product listing data from the category API.

        Returns:
            AlkotekaProductItem: Complete product item.
        """
        item = AlkotekaProductItem()

        # Timestamp
        item["timestamp"] = int(time.time())

        # RPC (unique product code) - using vendor_code
        item["RPC"] = str(product.get("vendor_code", ""))

        # URL
        item["url"] = listing_data.get(
            "product_url",
            f"https://alkoteka.com/product/"
            f"{listing_data.get('category_slug', '')}/"
            f"{product.get('slug', '')}",
        )

        # Title - with volume/color appended if not in name
        item["title"] = self._build_title(product)

        # Marketing tags (text-based only, not image-based)
        item["marketing_tags"] = self._extract_marketing_tags(
            product, listing_data
        )

        # Brand
        item["brand"] = self._extract_brand(product)

        # Section (category hierarchy)
        item["section"] = self._extract_section(product)

        # Price data
        item["price_data"] = self._build_price_data(product)

        # Stock
        item["stock"] = self._build_stock_data(product)

        # Assets
        item["assets"] = self._build_assets(product)

        # Metadata (description + characteristics)
        item["metadata"] = self._build_metadata(product)

        # Variants
        item["variants"] = self._count_variants(product)

        return item

    def _build_title(self, product):
        """
        Build product title, appending volume/color if not already present.

        Args:
            product: Product detail data.

        Returns:
            str: Formatted product title.
        """
        name = product.get("name", "")
        description_blocks = product.get("description_blocks", [])

        volume = ""
        color = ""

        for block in description_blocks:
            code = block.get("code", "")
            if code == "obem":
                unit = block.get("unit", "").strip()
                min_val = block.get("min")
                max_val = block.get("max")
                if min_val is not None:
                    volume = f"{min_val}{unit}"
            elif code == "cvet":
                values = block.get("values", [])
                if values:
                    color = values[0].get("name", "")

        additions = []
        if volume and volume.lower() not in name.lower():
            additions.append(volume)
        if color and color.lower() not in name.lower():
            additions.append(color)

        if additions:
            return f"{name}, {', '.join(additions)}"
        return name

    def _extract_marketing_tags(self, product, listing_data):
        """
        Extract text-based marketing tags from product data.

        Args:
            product: Product detail data.
            listing_data: Product listing data.

        Returns:
            list[str]: Marketing tag strings.
        """
        tags = []

        # From listing data action_labels
        for label in listing_data.get("action_labels", []):
            title = label.get("title", "")
            if title:
                tags.append(title)

        # From product filter_labels that are marketing-related
        for label in product.get("filter_labels", []):
            filter_type = label.get("filter", "")
            title = label.get("title", "")
            if filter_type == "tovary-so-skidkoi" and title:
                if title not in tags:
                    tags.append(title)

        # Check if product is new
        if product.get("new", False):
            if "Новинка" not in tags:
                tags.append("Новинка")

        return tags

    def _extract_brand(self, product):
        """
        Extract brand name from product description blocks.

        Args:
            product: Product detail data.

        Returns:
            str: Brand name or empty string.
        """
        for block in product.get("description_blocks", []):
            if block.get("code") == "brend":
                values = block.get("values", [])
                if values:
                    return values[0].get("name", "")
        return ""

    def _extract_section(self, product):
        """
        Build category hierarchy from product data.

        Args:
            product: Product detail data.

        Returns:
            list[str]: Category names from root to leaf.
        """
        section = []
        category = product.get("category", {})

        if category:
            parent = category.get("parent", {})
            if parent:
                # Check if parent has its own parent (grandparent)
                grandparent = parent.get("parent", {})
                if grandparent and grandparent.get("name"):
                    section.append(grandparent["name"])
                section.append(parent.get("name", ""))
            section.append(category.get("name", ""))

        return [s for s in section if s]

    def _build_price_data(self, product):
        """
        Build price data dictionary with discount calculation.

        Args:
            product: Product detail data.

        Returns:
            dict: Price data with current, original, and sale_tag.
        """
        current_price = float(product.get("price", 0))
        prev_price = product.get("prev_price")
        original_price = float(prev_price) if prev_price else current_price

        sale_tag = ""
        if prev_price and prev_price > 0 and current_price < original_price:
            discount = round(
                (1 - current_price / original_price) * 100
            )
            sale_tag = f"Скидка {discount}%"

        return {
            "current": current_price,
            "original": original_price,
            "sale_tag": sale_tag,
        }

    def _build_stock_data(self, product):
        """
        Build stock/availability data.

        Args:
            product: Product detail data.

        Returns:
            dict: Stock data with in_stock and count.
        """
        in_stock = product.get("available", False)
        count = product.get("quantity_total", 0)

        return {
            "in_stock": bool(in_stock),
            "count": int(count) if count else 0,
        }

    def _build_assets(self, product):
        """
        Build media assets dictionary.

        Args:
            product: Product detail data.

        Returns:
            dict: Assets with main_image, set_images, view360, video.
        """
        image_url = product.get("image_url", "")

        return {
            "main_image": image_url,
            "set_images": [image_url] if image_url else [],
            "view360": [],
            "video": [],
        }

    def _build_metadata(self, product):
        """
        Build metadata dictionary with description and all characteristics.

        Args:
            product: Product detail data.

        Returns:
            dict: Metadata with __description and characteristic key-value pairs.
        """
        metadata = {}

        # Description from text_blocks
        text_blocks = product.get("text_blocks", [])
        description = ""
        for block in text_blocks:
            if block.get("title", "").lower() == "описание":
                description = block.get("content", "")
                break
        if not description and text_blocks:
            description = text_blocks[0].get("content", "")

        metadata["__description"] = description

        # All characteristics from description_blocks
        for block in product.get("description_blocks", []):
            title = block.get("title", "")
            if not title:
                continue

            block_type = block.get("type", "")
            unit = block.get("unit", "").strip()

            if block_type == "range":
                min_val = block.get("min")
                max_val = block.get("max")
                if min_val is not None:
                    if min_val == max_val:
                        value = f"{min_val}{unit}"
                    else:
                        value = f"{min_val} - {max_val}{unit}"
                else:
                    value = ""
            elif block_type == "select":
                values = block.get("values", [])
                value = ", ".join(v.get("name", "") for v in values)
            else:
                value = str(block.get("values", ""))

            if value:
                metadata[title] = value

        # Additional metadata from product fields
        if product.get("vendor_code"):
            metadata["Артикул"] = str(product["vendor_code"])

        if product.get("country_name"):
            # Only add if not already present from description_blocks
            if "Страна" not in metadata:
                metadata["Страна"] = product["country_name"]

        if product.get("subname"):
            metadata["Оригинальное название"] = product["subname"]

        return metadata

    def _count_variants(self, product):
        """
        Count product variants (color or volume/mass only).

        On Alkoteka, products typically don't have in-page
        variant selectors for volume/color, so defaults to 1.

        Args:
            product: Product detail data.

        Returns:
            int: Number of variants.
        """
        # Alkoteka products don't have volume/color variant selectors
        # on the same product page. Each volume/color is a separate product.
        return 1

    def _build_product_list_url(self, category_slug, page=1):
        """
        Build the product listing API URL for a category page.

        Args:
            category_slug: Category slug string.
            page: Page number (1-based).

        Returns:
            str: Fully formed API URL.
        """
        params = {
            "root_category_slug": category_slug,
            "per_page": self.PER_PAGE,
            "page": page,
        }
        return f"{self.BASE_API_URL}/product?{urlencode(params)}"

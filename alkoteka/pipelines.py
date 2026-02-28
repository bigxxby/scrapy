"""
Scrapy Pipelines for Alkoteka spider.

Handles post-processing of scraped items:
- Data validation and cleaning.
- Ensuring all required fields are present with default values.
"""

import logging

logger = logging.getLogger(__name__)


class AlkotekaValidationPipeline:
    """
    Validates and normalizes scraped product items.

    Ensures all required fields are present with correct types.
    Fills missing fields with default values as per specification.
    """

    REQUIRED_FIELDS = {
        "timestamp": 0,
        "RPC": "",
        "url": "",
        "title": "",
        "marketing_tags": [],
        "brand": "",
        "section": [],
        "price_data": {"current": 0.0, "original": 0.0, "sale_tag": ""},
        "stock": {"in_stock": False, "count": 0},
        "assets": {
            "main_image": "",
            "set_images": [],
            "view360": [],
            "video": [],
        },
        "metadata": {"__description": ""},
        "variants": 1,
    }

    def process_item(self, item, spider):
        """Validate and fill missing fields with defaults."""
        for field, default in self.REQUIRED_FIELDS.items():
            if field not in item or item[field] is None:
                item[field] = default
                logger.debug(
                    "Field '%s' missing for product '%s', using default.",
                    field,
                    item.get("title", "unknown"),
                )

        # Ensure price_data sub-fields
        price_data = item.get("price_data", {})
        if not isinstance(price_data, dict):
            price_data = {}
        for key in ("current", "original", "sale_tag"):
            if key not in price_data:
                price_data[key] = self.REQUIRED_FIELDS["price_data"][key]
        item["price_data"] = price_data

        # Ensure stock sub-fields
        stock = item.get("stock", {})
        if not isinstance(stock, dict):
            stock = {}
        for key in ("in_stock", "count"):
            if key not in stock:
                stock[key] = self.REQUIRED_FIELDS["stock"][key]
        item["stock"] = stock

        # Ensure assets sub-fields
        assets = item.get("assets", {})
        if not isinstance(assets, dict):
            assets = {}
        for key in ("main_image", "set_images", "view360", "video"):
            if key not in assets:
                assets[key] = self.REQUIRED_FIELDS["assets"][key]
        item["assets"] = assets

        # Ensure metadata has __description
        metadata = item.get("metadata", {})
        if not isinstance(metadata, dict):
            metadata = {}
        if "__description" not in metadata:
            metadata["__description"] = ""
        item["metadata"] = metadata

        return item

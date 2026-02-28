"""
Scrapy Item definitions for Alkoteka spider.
Defines the structured data format for scraped products.
"""

import scrapy


class PriceData(scrapy.Item):
    """Price information for a product."""
    current = scrapy.Field()
    original = scrapy.Field()
    sale_tag = scrapy.Field()


class StockData(scrapy.Item):
    """Stock/availability information for a product."""
    in_stock = scrapy.Field()
    count = scrapy.Field()


class AssetsData(scrapy.Item):
    """Media assets for a product."""
    main_image = scrapy.Field()
    set_images = scrapy.Field()
    view360 = scrapy.Field()
    video = scrapy.Field()


class AlkotekaProductItem(scrapy.Item):
    """
    Complete product item matching the required output format.

    Fields:
        timestamp: Collection timestamp (int).
        RPC: Unique product code (str).
        url: Product page URL (str).
        title: Product name, including color/volume if applicable (str).
        marketing_tags: List of marketing tags (list[str]).
        brand: Product brand (str).
        section: Category hierarchy (list[str]).
        price_data: Pricing details (dict).
        stock: Availability info (dict).
        assets: Media links (dict).
        metadata: Description and characteristics (dict).
        variants: Number of color/volume variants (int).
    """
    timestamp = scrapy.Field()
    RPC = scrapy.Field()
    url = scrapy.Field()
    title = scrapy.Field()
    marketing_tags = scrapy.Field()
    brand = scrapy.Field()
    section = scrapy.Field()
    price_data = scrapy.Field()
    stock = scrapy.Field()
    assets = scrapy.Field()
    metadata = scrapy.Field()
    variants = scrapy.Field()

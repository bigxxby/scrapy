"""
Scrapy Middlewares for Alkoteka spider.

Includes:
- RegionMiddleware: Injects city_uuid parameter for Krasnodar region.
- ProxyMiddleware: Rotates through free proxy servers.
- AgeVerificationMiddleware: Handles age verification cookies.
"""

import logging
import random
from urllib.parse import urlencode, urlparse, parse_qs, urlunparse

import scrapy
from scrapy import signals
from scrapy.http import HtmlResponse

logger = logging.getLogger(__name__)


class RegionMiddleware:
    """
    Middleware that ensures all API requests include the correct city_uuid
    parameter for the configured region (default: Krasnodar).

    The city_uuid is appended as a query parameter to every request
    going to the Alkoteka API, ensuring region-specific data is returned
    (prices, availability, store listings).
    """

    def __init__(self, city_uuid):
        self.city_uuid = city_uuid

    @classmethod
    def from_crawler(cls, crawler):
        city_uuid = crawler.settings.get(
            "ALKOTEKA_CITY_UUID",
            "4a70f9e0-46ae-11e7-83ff-00155d026416",  # Krasnodar
        )
        middleware = cls(city_uuid)
        return middleware

    def process_request(self, request, spider):
        """Inject city_uuid into API request query parameters."""
        parsed = urlparse(request.url)
        params = parse_qs(parsed.query)

        if "city_uuid" not in params:
            params["city_uuid"] = [self.city_uuid]
            new_query = urlencode(params, doseq=True)
            new_url = urlunparse(parsed._replace(query=new_query))
            request = request.replace(url=new_url)
            return request

        return None


class ProxyMiddleware:
    """
    Middleware that rotates requests through a list of free proxy servers.

    Proxy list can be configured via PROXY_LIST setting in settings.py.
    If no proxies are configured or all fail, requests proceed without proxy.

    Supports HTTP/HTTPS proxies in format: http://ip:port or http://user:pass@ip:port
    """

    def __init__(self, proxy_list):
        self.proxy_list = proxy_list
        self.failed_proxies = set()

    @classmethod
    def from_crawler(cls, crawler):
        proxy_list = crawler.settings.getlist("PROXY_LIST", [])
        middleware = cls(proxy_list)
        crawler.signals.connect(
            middleware.spider_opened, signal=signals.spider_opened
        )
        return middleware

    def spider_opened(self, spider):
        if self.proxy_list:
            logger.info(
                "ProxyMiddleware enabled with %d proxies", len(self.proxy_list)
            )
        else:
            logger.info(
                "ProxyMiddleware: No proxies configured. "
                "Set PROXY_LIST in settings.py to enable proxy rotation."
            )

    def process_request(self, request, spider):
        """Assign a random proxy from the pool to the request."""
        if not self.proxy_list:
            return None

        available = [p for p in self.proxy_list if p not in self.failed_proxies]
        if not available:
            logger.warning("All proxies failed. Resetting proxy pool.")
            self.failed_proxies.clear()
            available = self.proxy_list

        proxy = random.choice(available)
        request.meta["proxy"] = proxy
        logger.debug("Using proxy: %s", proxy)
        return None

    def process_exception(self, request, exception, spider):
        """Mark failed proxy and retry without it."""
        proxy = request.meta.get("proxy")
        if proxy:
            self.failed_proxies.add(proxy)
            logger.warning(
                "Proxy %s failed (%s). Marked as failed.", proxy, exception
            )
        return None


class AgeVerificationMiddleware:
    """
    Middleware that adds the age verification cookie to all requests.

    Alkoteka.com requires age confirmation (18+) via a cookie.
    This middleware automatically sets the necessary cookie so
    that product data is accessible.
    """

    def process_request(self, request, spider):
        """Add age verification cookie to request."""
        request.cookies["age_confirmed"] = "true"
        return None

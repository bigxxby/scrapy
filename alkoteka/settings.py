"""
Scrapy settings for Alkoteka project.

For full settings reference, see:
https://docs.scrapy.org/en/latest/topics/settings.html
"""

BOT_NAME = "alkoteka"
SPIDER_MODULES = ["alkoteka.spiders"]
NEWSPIDER_MODULE = "alkoteka.spiders"

# --------------------------------------------------------------------------
# Region Configuration
# --------------------------------------------------------------------------
# Krasnodar city UUID (default region for scraping)
ALKOTEKA_CITY_UUID = "4a70f9e0-46ae-11e7-83ff-00155d026416"

# City name for reference
ALKOTEKA_CITY_NAME = "Краснодар"

# --------------------------------------------------------------------------
# Crawl Politeness
# --------------------------------------------------------------------------
ROBOTSTXT_OBEY = False  # API-based scraping, no robots.txt for API

# Identify ourselves
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)

# Concurrent requests settings
CONCURRENT_REQUESTS = 8
CONCURRENT_REQUESTS_PER_DOMAIN = 8

# Download delay between requests (be respectful)
DOWNLOAD_DELAY = 0.5

# Disable cookies (we use query parameters for region)
COOKIES_ENABLED = False

# --------------------------------------------------------------------------
# Downloader Middlewares
# --------------------------------------------------------------------------
DOWNLOADER_MIDDLEWARES = {
    # Region middleware: injects city_uuid into all API requests
    "alkoteka.middlewares.RegionMiddleware": 400,
    # Proxy middleware: rotates through free proxies (if configured)
    "alkoteka.middlewares.ProxyMiddleware": 410,
    # Age verification middleware
    "alkoteka.middlewares.AgeVerificationMiddleware": 420,
}

# --------------------------------------------------------------------------
# Item Pipelines
# --------------------------------------------------------------------------
ITEM_PIPELINES = {
    "alkoteka.pipelines.AlkotekaValidationPipeline": 300,
}

# --------------------------------------------------------------------------
# Proxy Configuration (optional)
# --------------------------------------------------------------------------
# Uncomment and add proxies to enable proxy rotation:
# PROXY_LIST = [
#     "http://proxy1_ip:port",
#     "http://proxy2_ip:port",
#     "http://user:password@proxy3_ip:port",
# ]
PROXY_LIST = []

# --------------------------------------------------------------------------
# Retry Settings
# --------------------------------------------------------------------------
RETRY_ENABLED = True
RETRY_TIMES = 3
RETRY_HTTP_CODES = [500, 502, 503, 504, 408, 429]

# --------------------------------------------------------------------------
# Logging
# --------------------------------------------------------------------------
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s [%(name)s] %(levelname)s: %(message)s"

# --------------------------------------------------------------------------
# Feed Export (JSON output)
# --------------------------------------------------------------------------
FEED_EXPORT_ENCODING = "utf-8"

# Twisted reactor
TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"

# --------------------------------------------------------------------------
# AutoThrottle (adaptive request throttling)
# --------------------------------------------------------------------------
AUTOTHROTTLE_ENABLED = True
AUTOTHROTTLE_START_DELAY = 0.5
AUTOTHROTTLE_MAX_DELAY = 5
AUTOTHROTTLE_TARGET_CONCURRENCY = 4.0

# --------------------------------------------------------------------------
# HTTP Cache (useful during development)
# --------------------------------------------------------------------------
# HTTPCACHE_ENABLED = True
# HTTPCACHE_EXPIRATION_SECS = 3600
# HTTPCACHE_DIR = "httpcache"

# Default request headers
DEFAULT_REQUEST_HEADERS = {
    "Accept": "application/json",
    "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
}

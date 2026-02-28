# Alkoteka.com Scrapy Parser

Парсер для сбора информации о товарах интернет-магазина [alkoteka.com](https://alkoteka.com) с использованием фреймворка **Scrapy**.

## Описание

Парсер собирает данные о товарах из заданных категорий алкогольного интернет-магазина Alkoteka. Сайт является SPA-приложением (React), поэтому парсинг осуществляется через внутренний REST API (`/web-api/v1`), а не через HTML-разметку.

### Возможности

- ✅ Сбор данных из нескольких категорий с пагинацией
- ✅ Поддержка региона (по умолчанию — **Краснодар**)
- ✅ Подключение через прокси (ротация списка прокси)
- ✅ Подтверждение возраста через cookie
- ✅ Валидация и нормализация данных через pipeline
- ✅ Структурированный вывод в формате JSON
- ✅ Настраиваемые задержки и автоматическое троттлинг

## Структура проекта

```
scrapy/
├── scrapy.cfg                        # Конфигурация Scrapy-проекта
├── urls.txt                          # Входные данные: список URL категорий
├── README.md                         # Документация
└── alkoteka/                         # Пакет проекта
    ├── __init__.py
    ├── settings.py                   # Настройки: регион, прокси, middleware
    ├── items.py                      # Определение структуры данных (Item)
    ├── middlewares.py                # Middleware: регион, прокси, возраст
    ├── pipelines.py                  # Pipeline: валидация данных
    └── spiders/
        ├── __init__.py
        └── alkoteka_spider.py        # Основной паук
```

## Требования

- Python 3.8+
- Scrapy 2.7+ (протестировано на Scrapy 2.13)

## Установка

```bash
# Клонировать репозиторий / скопировать файлы
cd scrapy

# Установить зависимости
pip install scrapy
```

## Запуск

### Базовый запуск

```bash
scrapy crawl alkoteka -O result.json
```

### Запуск с ограничением количества товаров (для тестирования)

```bash
scrapy crawl alkoteka -O result.json -s CLOSESPIDER_ITEMCOUNT=10
```

### Запуск с логированием в файл

```bash
scrapy crawl alkoteka -O result.json --logfile crawl.log
```

## Входные данные

### Файл `urls.txt`

Список URL категорий, по одному на строку:

```
https://alkoteka.com/catalog/slaboalkogolnye-napitki-2
https://alkoteka.com/catalog/vino
https://alkoteka.com/catalog/krepkiy-alkogol
```

Для изменения списка категорий достаточно отредактировать этот файл.

### Альтернативный вариант

Если файл `urls.txt` отсутствует, используется встроенный список `START_URLS` в файле `alkoteka/spiders/alkoteka_spider.py`:

```python
START_URLS = [
    "https://alkoteka.com/catalog/slaboalkogolnye-napitki-2",
    "https://alkoteka.com/catalog/vino",
    "https://alkoteka.com/catalog/krepkiy-alkogol",
]
```

### Текущие категории

| Категория | URL | Кол-во товаров |
|-----------|-----|----------------|
| Слабоалкогольные напитки | `/catalog/slaboalkogolnye-napitki-2` | ~271 |
| Вино | `/catalog/vino` | ~2778 |
| Крепкий алкоголь | `/catalog/krepkiy-alkogol` | ~2252 |

**Итого:** ~5300 товаров

## Выходные данные

Результат сохраняется в JSON-файл. Каждый товар представлен словарём со следующими полями:

```json
{
    "timestamp": 1772311828,
    "RPC": "39020",
    "url": "https://alkoteka.com/product/sidr-medovukha-1/medovyy-napitok-khmelnoy-med-tradicionnyy_39020",
    "title": "Медовый напиток Хмельной мёд Традиционный, 0.33л.",
    "marketing_tags": [],
    "brand": "Медоварус",
    "section": ["Слабоалкогольные напитки", "Сидр, медовуха"],
    "price_data": {
        "current": 149.0,
        "original": 149.0,
        "sale_tag": ""
    },
    "stock": {
        "in_stock": true,
        "count": 4196
    },
    "assets": {
        "main_image": "https://web.alkoteka.com/storage/product/bc/f2/39020_image.png",
        "set_images": ["https://web.alkoteka.com/storage/product/bc/f2/39020_image.png"],
        "view360": [],
        "video": []
    },
    "metadata": {
        "__description": "В аромате - тона меда и пряностей...",
        "Производитель": "Medovarus",
        "Бренд": "Медоварус",
        "Объем": "0.33л.",
        "Крепость": "5.7%",
        "Страна": "Россия",
        "Артикул": "39020"
    },
    "variants": 1
}
```

### Описание полей

| Поле | Тип | Описание |
|------|-----|----------|
| `timestamp` | `int` | Unix timestamp момента сбора данных |
| `RPC` | `str` | Уникальный код товара (vendor_code) |
| `url` | `str` | Полная ссылка на страницу товара |
| `title` | `str` | Название товара. Если объём/цвет есть в характеристиках, но нет в названии — добавляется автоматически |
| `marketing_tags` | `list[str]` | Маркетинговые тэги (акции, скидки, новинки) |
| `brand` | `str` | Бренд товара |
| `section` | `list[str]` | Иерархия категорий от корневой до текущей |
| `price_data.current` | `float` | Текущая цена (со скидкой, если есть) |
| `price_data.original` | `float` | Оригинальная цена |
| `price_data.sale_tag` | `str` | Процент скидки в формате `"Скидка X%"` или пустая строка |
| `stock.in_stock` | `bool` | Наличие товара |
| `stock.count` | `int` | Количество в наличии (0, если информация недоступна) |
| `assets.main_image` | `str` | URL основного изображения |
| `assets.set_images` | `list[str]` | Все изображения товара |
| `assets.view360` | `list[str]` | Изображения 360° (не поддерживается сайтом) |
| `assets.video` | `list[str]` | Видео товара (не поддерживается сайтом) |
| `metadata.__description` | `str` | Текстовое описание товара |
| `metadata.*` | `str` | Все характеристики товара (Производитель, Объем, Крепость и т.д.) |
| `variants` | `int` | Количество вариантов товара (объём/цвет) |

## Настройки

### Регион (город)

По умолчанию установлен **Краснодар**. Для изменения региона отредактируйте `alkoteka/settings.py`:

```python
# UUID города Краснодар
ALKOTEKA_CITY_UUID = "4a70f9e0-46ae-11e7-83ff-00155d026416"
```

UUID других городов можно получить через API: `GET https://alkoteka.com/web-api/v1/city`

### Прокси

Для использования прокси добавьте список в `alkoteka/settings.py`:

```python
PROXY_LIST = [
    "http://user:pass@proxy1.example.com:8080",
    "http://user:pass@proxy2.example.com:8080",
    "socks5://user:pass@proxy3.example.com:1080",
]
```

Middleware автоматически ротирует прокси из списка. При ошибке прокси помечается как сбойный и исключается из ротации до тех пор, пока все прокси не будут исчерпаны (после чего пул сбрасывается).

Если `PROXY_LIST` пуст — запросы отправляются без прокси.

### Скорость парсинга

```python
# Максимальное число параллельных запросов
CONCURRENT_REQUESTS = 8

# Базовая задержка между запросами (сек)
DOWNLOAD_DELAY = 0.5

# Автоматическое регулирование скорости
AUTOTHROTTLE_ENABLED = True
AUTOTHROTTLE_START_DELAY = 1
AUTOTHROTTLE_MAX_DELAY = 10
AUTOTHROTTLE_TARGET_CONCURRENCY = 4.0
```

## Архитектура

### Паук (`AlkotekaSpider`)

- Загружает список категорий из `urls.txt` или `START_URLS`
- Извлекает slug категории из URL (например, `vino` из `https://alkoteka.com/catalog/vino`)
- Для каждой категории запрашивает страницы товаров через API с пагинацией
- Для каждого товара запрашивает детальную информацию
- Формирует структурированный `AlkotekaProductItem`

### Middleware

| Middleware | Порядок | Описание |
|------------|---------|----------|
| `RegionMiddleware` | 400 | Добавляет `city_uuid` параметр ко всем запросам |
| `ProxyMiddleware` | 410 | Ротация прокси из настраиваемого списка |
| `AgeVerificationMiddleware` | 420 | Устанавливает cookie подтверждения возраста |

### Pipeline

| Pipeline | Порядок | Описание |
|----------|---------|----------|
| `AlkotekaValidationPipeline` | 300 | Проверяет наличие и типы обязательных полей, заполняет отсутствующие значениями по умолчанию |

### API Endpoints

Сайт alkoteka.com — это SPA на React. Данные загружаются через внутренний REST API:

| Endpoint | Метод | Описание |
|----------|-------|----------|
| `/web-api/v1/product` | GET | Список товаров с пагинацией. Параметры: `root_category_slug`, `per_page`, `page`, `city_uuid` |
| `/web-api/v1/product/<slug>` | GET | Детальная информация о товаре. Параметры: `city_uuid` |
| `/web-api/v1/city` | GET | Список городов с UUID |
| `/web-api/v1/category` | GET | Дерево категорий |

## Примечания

- Сайт является SPA-приложением (React), HTML-страницы содержат пустой `<div id="root">`. Все данные получаются через REST API.
- Параметр `per_page` в API имеет минимальное значение 4.
- Для региона Краснодар могут отличаться цены, наличие и ассортимент товаров.
- Поля `view360` и `video` всегда пустые, так как сайт не поддерживает эти форматы контента.
- `variants` всегда равен 1, так как на Alkoteka каждый вариант (объём) представлен отдельным товаром.
- Парсер использует только Scrapy без Playwright, Selenium или headless-браузеров.

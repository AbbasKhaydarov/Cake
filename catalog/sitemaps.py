from django.contrib.sitemaps import Sitemap

from .models import Category, Product


# Формирует карту адресов опубликованных товаров для русского и узбекского сайтов.
class ProductSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.8

    # Запоминает язык, для которого строится список адресов.
    def __init__(self, language):
        self.language = language

    # Выбирает товары, доступные посетителям.
    def items(self):
        return Product.objects.filter(
            is_published=True, is_deleted=False, category__is_active=True
        ).select_related("category")

    # Возвращает языковой адрес страницы товара.
    def location(self, product):
        return f"/{self.language}/product/{product.slug}/"

    # Передаёт поисковику дату последнего изменения товара.
    def lastmod(self, product):
        return product.updated_at


# Добавляет языковые страницы каталога в карту сайта.
class CatalogSitemap(Sitemap):
    changefreq = "daily"
    priority = 1.0

    # Запоминает язык страницы каталога.
    def __init__(self, language):
        self.language = language

    # Возвращает единственную главную страницу каталога.
    def items(self):
        return ["catalog"]

    # Строит URL главной страницы на выбранном языке.
    def location(self, item):
        return f"/{self.language}/"


# Добавляет активные категории на обоих языках в карту сайта.
class CategorySitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.6

    # Запоминает язык адресов категорий.
    def __init__(self, language):
        self.language = language

    # Выбирает категории, которые видны посетителям.
    def items(self):
        return Category.objects.filter(is_active=True)

    # Возвращает адрес выбранной категории на нужном языке.
    def location(self, category):
        return f"/{self.language}/category/{category.slug}/"

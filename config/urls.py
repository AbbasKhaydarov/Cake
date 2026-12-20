from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path

from catalog.sitemaps import CatalogSitemap, CategorySitemap, ProductSitemap

sitemaps = {
    "catalog_ru": CatalogSitemap("ru"),
    "catalog_uz": CatalogSitemap("uz"),
    "categories_ru": CategorySitemap("ru"),
    "categories_uz": CategorySitemap("uz"),
    "products_ru": ProductSitemap("ru"),
    "products_uz": ProductSitemap("uz"),
}

urlpatterns = [
    path(settings.ADMIN_URL, admin.site.urls),
    path("sitemap.xml", sitemap, {"sitemaps": sitemaps}, name="django.contrib.sitemaps.views.sitemap"),
    path("", include("catalog.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

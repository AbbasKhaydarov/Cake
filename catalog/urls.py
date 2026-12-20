from django.urls import path, register_converter

from . import views

app_name = "catalog"


# Разрешает использовать кириллицу в адресах товаров и категорий.
class UnicodeSlugConverter:
    regex = r"[-\w]+"

    # Преобразует часть URL в значение, которое получит представление Django.
    def to_python(self, value):
        return value

    # Преобразует адрес модели в строку URL.
    def to_url(self, value):
        return str(value)


register_converter(UnicodeSlugConverter, "unicode_slug")

urlpatterns = [
    path("", views.home_redirect, name="home"),
    path("language/<str:language>/", views.set_language, name="set_language"),
    path("<str:language>/", views.product_list, name="product_list"),
    path("<str:language>/category/<unicode_slug:category_slug>/", views.product_list, name="category"),
    path("<str:language>/product/<unicode_slug:slug>/", views.product_detail, name="product_detail"),
]

from io import BytesIO
from tempfile import TemporaryDirectory

from django.core.exceptions import ValidationError
from django.db.models.deletion import ProtectedError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import Category, Product, ProductImage, SiteContent


# Создаёт небольшую тестовую фотографию для проверки загрузки.
def make_image(name="cake.jpg", color=(200, 100, 80)):
    buffer = BytesIO()
    Image.new("RGB", (80, 60), color).save(buffer, format="JPEG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/jpeg")


# Подготавливает временную папку, категорию и вспомогательное создание товара.
class CatalogTestCase(TestCase):
    # Создаёт временное хранилище и тестовую категорию перед каждой проверкой.
    def setUp(self):
        self.temp_media = TemporaryDirectory()
        self.media_override = override_settings(MEDIA_ROOT=self.temp_media.name)
        self.media_override.enable()
        self.category = Category.objects.create(
            name_ru="Торты", name_uz="Tortlar", slug="cakes"
        )

    # Отключает временные настройки и удаляет тестовую папку после проверки.
    def tearDown(self):
        self.media_override.disable()
        self.temp_media.cleanup()

    # Создаёт опубликованный товар с основной фотографией для тестов.
    def create_product(self, **kwargs):
        values = {
            "name_ru": "Шоколадный торт",
            "name_uz": "Shokoladli tort",
            "description_ru": "Нежный шоколадный торт.",
            "description_uz": "Yumshoq shokoladli tort.",
            "price": "250000.00",
            "category": self.category,
            "is_published": True,
        }
        values.update(kwargs)
        product = Product.objects.create(**values)
        ProductImage.objects.create(product=product, image=make_image(), is_primary=True)
        return product


# Проверяет правила хранения товаров и фотографий.
class ProductModelTests(CatalogTestCase):
    # Проверяет автоматическое создание неповторяющихся адресов товара.
    def test_slug_is_created_from_name_and_is_unique(self):
        first = Product.objects.create(name_ru="Шоколадный торт", price="100000")
        second = Product.objects.create(name_ru="Шоколадный торт", price="120000")
        self.assertTrue(first.slug)
        self.assertNotEqual(first.slug, second.slug)

    # Проверяет, что товар нельзя опубликовать без переводов.
    def test_product_cannot_be_published_without_bilingual_content(self):
        product = Product(
            name_ru="Торт",
            name_uz="",
            description_ru="Описание",
            description_uz="",
            price="100000",
            category=self.category,
            is_published=True,
        )
        with self.assertRaises(ValidationError) as error:
            product.full_clean()
        self.assertIn("name_uz", error.exception.message_dict)
        self.assertIn("description_uz", error.exception.message_dict)

    # Проверяет защиту категории от удаления при наличии товаров.
    def test_category_cannot_be_deleted_while_products_are_attached(self):
        self.create_product()
        with self.assertRaises(ProtectedError):
            self.category.delete()

    # Проверяет создание адреса категории из её русского названия.
    def test_category_slug_is_generated_from_name(self):
        category = Category.objects.create(name_ru="Праздничные торты", name_uz="Bayram tortlari")
        self.assertEqual(category.slug, "праздничные-торты")

    # Проверяет преобразование новой фотографии в формат WebP.
    def test_uploaded_image_is_converted_to_webp(self):
        product = Product.objects.create(name_ru="Торт", price="100000")
        photo = ProductImage.objects.create(product=product, image=make_image())
        self.assertTrue(photo.image.name.endswith(".webp"))
        with Image.open(photo.image.path) as image:
            self.assertEqual(image.format, "WEBP")

    # Проверяет, что у одного товара остаётся только одна основная фотография.
    def test_product_has_only_one_primary_image(self):
        product = Product.objects.create(name_ru="Торт", price="100000")
        first = ProductImage.objects.create(product=product, image=make_image("first.jpg"), is_primary=True)
        second = ProductImage.objects.create(product=product, image=make_image("second.jpg"), is_primary=True)
        first.refresh_from_db()
        self.assertFalse(first.is_primary)
        self.assertTrue(second.is_primary)

    # Проверяет запрет публикации товара без основной фотографии.
    def test_published_product_requires_a_primary_image(self):
        product = Product.objects.create(
            name_ru="Торт", name_uz="Tort", description_ru="Описание", description_uz="Tavsif",
            price="100000", category=self.category,
        )
        product.is_published = True
        with self.assertRaises(ValidationError) as error:
            product.full_clean()
        self.assertIn("is_published", error.exception.message_dict)


# Проверяет публичные страницы каталога и поведение посетителя.
class CatalogViewTests(CatalogTestCase):
    # Проверяет фильтр по категории и скрытие неопубликованных товаров.
    def test_only_published_products_are_listed_and_category_filter_works(self):
        published = self.create_product()
        Product.objects.create(name_ru="Черновик", price="100000", category=self.category)
        other_category = Category.objects.create(name_ru="Пирожные", name_uz="Shirinlik", slug="pastries")
        other_product = Product.objects.create(
            name_ru="Пирожное", name_uz="Pirojniy", description_ru="Описание", description_uz="Tavsif",
            price="50000", category=other_category, is_published=True,
        )
        ProductImage.objects.create(product=other_product, image=make_image("pastry.jpg"), is_primary=True)

        response = self.client.get(reverse("catalog:product_list", kwargs={"language": "ru"}))
        self.assertContains(response, published.name_ru)
        self.assertNotContains(response, "Черновик")

        response = self.client.get(reverse("catalog:category", kwargs={"language": "ru", "category_slug": "cakes"}))
        self.assertContains(response, published.name_ru)
        self.assertNotContains(response, other_product.name_ru)

    # Проверяет порядок товаров, заданный администратором.
    def test_catalog_uses_manual_display_order(self):
        later = self.create_product(name_ru="Второй торт", slug="second", sort_order=20)
        first = self.create_product(name_ru="Первый торт", slug="first", sort_order=1)
        response = self.client.get(reverse("catalog:product_list", kwargs={"language": "ru"}))
        self.assertEqual(list(response.context["products"]), [first, later])

    # Проверяет разбиение длинного каталога на страницы.
    def test_catalog_is_paginated(self):
        for number in range(13):
            product = Product.objects.create(
                name_ru=f"Торт {number}", name_uz=f"Tort {number}",
                description_ru="Описание", description_uz="Tavsif", price="100000",
                category=self.category, is_published=True, sort_order=number,
            )
            ProductImage.objects.create(product=product, image=make_image(f"cake-{number}.jpg"), is_primary=True)
        response = self.client.get(reverse("catalog:product_list", kwargs={"language": "ru"}))
        self.assertEqual(len(response.context["products"]), 12)
        self.assertTrue(response.context["page_obj"].has_next())

    # Проверяет, что повторный просмотр в одной сессии не меняет счётчик.
    def test_product_detail_increments_view_once_per_session(self):
        product = self.create_product()
        url = reverse("catalog:product_detail", kwargs={"language": "ru", "slug": product.slug})
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.get(url).status_code, 200)
        product.refresh_from_db()
        self.assertEqual(product.views, 1)

    # Проверяет вывод загруженной фотографии на странице товара.
    def test_product_gallery_uses_uploaded_photo(self):
        product = self.create_product()
        response = self.client.get(reverse("catalog:product_detail", kwargs={"language": "ru", "slug": product.slug}))
        photo_url = product.images.first().image.url
        self.assertContains(response, photo_url)
        self.assertTrue(photo_url.endswith(".webp"))
        self.assertTrue(product.images.first().image.storage.exists(product.images.first().image.name))

    # Проверяет наличие заголовка и форматированных абзацев описания.
    def test_product_description_is_formatted_as_paragraphs(self):
        product = self.create_product(description_ru="Первый абзац.\n\nВторой абзац.")
        response = self.client.get(reverse("catalog:product_detail", kwargs={"language": "ru", "slug": product.slug}))
        self.assertContains(response, "Описание")
        self.assertContains(response, "<p>Первый абзац.</p>")
        self.assertContains(response, "<p>Второй абзац.</p>")

    # Проверяет, что страница показывает заданную ссылку Telegram для заказа.
    def test_order_contact_uses_business_telegram_link(self):
        product = self.create_product()
        response = self.client.get(reverse("catalog:product_detail", kwargs={"language": "ru", "slug": product.slug}))
        self.assertContains(response, "https://t.me/Shakxzoda_cake")
        self.assertContains(response, "@Shakxzoda_cake")

    @override_settings(TELEGRAM_USERNAME="cake_admin")
    # Проверяет ссылку Telegram и подготовленный текст заказа.
    def test_telegram_link_has_encoded_product_message(self):
        product = self.create_product()
        response = self.client.get(reverse("catalog:product_detail", kwargs={"language": "ru", "slug": product.slug}))
        self.assertContains(response, "https://t.me/cake_admin?text=")
        self.assertContains(response, "250%20000")

    # Проверяет, что скрытый и мягко удалённый товар недоступны посетителям.
    def test_soft_deleted_or_hidden_products_are_not_public(self):
        product = self.create_product(is_published=False)
        url = reverse("catalog:product_detail", kwargs={"language": "ru", "slug": product.slug})
        self.assertEqual(self.client.get(url).status_code, 404)
        product.is_deleted = True
        product.save(update_fields=["is_deleted"])
        self.assertEqual(self.client.get(url).status_code, 404)

    # Проверяет отображение узбекского перевода на узбекской странице.
    def test_language_switch_persists_through_navigation(self):
        product = self.create_product()
        response = self.client.get(reverse("catalog:product_detail", kwargs={"language": "uz", "slug": product.slug}))
        self.assertContains(response, "Shokoladli tort")

    # Проверяет, что карта сайта содержит опубликованный товар.
    def test_sitemap_includes_public_product(self):
        product = self.create_product()
        response = self.client.get(reverse("django.contrib.sitemaps.views.sitemap"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, product.slug)

    # Проверяет, что текст главной страницы можно изменить через модель настроек.
    def test_homepage_content_can_be_managed(self):
        content = SiteContent.objects.get(pk=1)
        content.hero_title_ru = "Наши торты"
        content.save()
        response = self.client.get(reverse("catalog:product_list", kwargs={"language": "ru"}))
        self.assertContains(response, "Наши торты")


from io import BytesIO

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.validators import FileExtensionValidator, MinValueValidator
from django.dispatch import receiver
from django.db import models, transaction
from django.db.models.signals import post_delete
from django.utils import timezone
from django.urls import reverse
from django.utils.text import slugify
from PIL import Image


# Проверяет, что загружаемая фотография не превышает допустимый размер.
def validate_image_size(image):
    if image.size > 10 * 1024 * 1024:
        raise ValidationError("Размер изображения не должен превышать 10 МБ.")


# Хранит названия, переводы и порядок показа категории тортов.
class Category(models.Model):
    name_ru = models.CharField("Название на русском", max_length=100)
    name_uz = models.CharField("Название на узбекском", max_length=100)
    slug = models.SlugField("Адрес", max_length=120, unique=True, blank=True, allow_unicode=True)
    description_ru = models.TextField("Описание на русском", blank=True)
    description_uz = models.TextField("Описание на узбекском", blank=True)
    sort_order = models.PositiveSmallIntegerField("Порядок отображения", default=0)
    is_active = models.BooleanField("Активна", default=True)

    # Задаёт порядок категорий и подписи модели в админке.
    class Meta:
        ordering = ["sort_order", "name_ru"]
        verbose_name = "категория"
        verbose_name_plural = "категории"

    # Возвращает русское название категории для админки и журналов.
    def __str__(self):
        return self.name_ru

    # Создаёт адрес категории из названия, если адрес не задан вручную.
    def save(self, *args, **kwargs):
        if not self.slug and self.name_ru:
            base_slug = slugify(self.name_ru, allow_unicode=True) or "category"
            candidate = base_slug
            number = 2
            while Category.objects.filter(slug=candidate).exclude(pk=self.pk).exists():
                candidate = f"{base_slug}-{number}"
                number += 1
            self.slug = candidate
        super().save(*args, **kwargs)


# Хранит редактируемые тексты главной страницы на двух языках.
class SiteContent(models.Model):
    hero_title_ru = models.CharField("Заголовок главной на русском", max_length=180, default="Вкус, который запоминается")
    hero_title_uz = models.CharField("Заголовок главной на узбекском", max_length=180, default="Yodda qoladigan ta’m")
    hero_text_ru = models.TextField("Текст главной на русском", default="Авторские торты ручной работы для тёплых встреч и важных дат.")
    hero_text_uz = models.TextField("Текст главной на узбекском", default="Muhim kunlaringiz uchun qo‘lda tayyorlangan tortlar.")
    about_ru = models.TextField("Блок «О нас» на русском", default="Выслушаем ваши пожелания и приготовим торт специально для вашего события.")
    about_uz = models.TextField("Блок «О нас» на узбекском", default="Sizning xohishingizni eshitamiz va har bir tortni alohida tayyorlaymiz.")

    # Задаёт подписи блока текстов главной страницы в админке.
    class Meta:
        verbose_name = "содержание главной страницы"
        verbose_name_plural = "содержание главной страницы"

    # Сохраняет содержимое в единственной записи настроек сайта.
    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    # Показывает понятное название записи в админке.
    def __str__(self):
        return "Содержание главной страницы"


# Хранит товар, переводы, цену, категорию и состояние публикации.
class Product(models.Model):
    name_ru = models.CharField("Название на русском", max_length=150)
    name_uz = models.CharField("Название на узбекском", max_length=150, blank=True)
    slug = models.SlugField("Адрес", max_length=180, unique=True, blank=True, allow_unicode=True)
    description_ru = models.TextField("Описание на русском", blank=True)
    description_uz = models.TextField("Описание на узбекском", blank=True)
    price = models.DecimalField(
        "Цена, сум", max_digits=12, decimal_places=2, validators=[MinValueValidator(0)]
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products",
        verbose_name="Категория",
        null=True,
        blank=True,
    )
    views = models.PositiveIntegerField("Просмотры", default=0, editable=False)
    sort_order = models.PositiveSmallIntegerField("Порядок отображения", default=0)
    is_published = models.BooleanField("Опубликован", default=False)
    is_deleted = models.BooleanField("Удалён", default=False, editable=False)
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)
    updated_at = models.DateTimeField("Дата изменения", auto_now=True)

    # Сортирует товары и задаёт русские подписи в админке.
    class Meta:
        ordering = ["sort_order", "-created_at"]
        verbose_name = "товар"
        verbose_name_plural = "товары"

    # Возвращает русское название товара для админки и журналов.
    def __str__(self):
        return self.name_ru

    # Создаёт уникальный адрес товара, если он ещё не задан.
    def save(self, *args, **kwargs):
        if not self.slug and self.name_ru:
            base_slug = slugify(self.name_ru, allow_unicode=True) or "product"
            candidate = base_slug
            number = 2
            while Product.objects.filter(slug=candidate).exclude(pk=self.pk).exists():
                candidate = f"{base_slug}-{number}"
                number += 1
            self.slug = candidate
        super().save(*args, **kwargs)

    # Запрещает публикацию товара без обязательных переводов и категории.
    def clean(self):
        super().clean()
        if self.is_published and not self.is_deleted:
            errors = {}
            for field in ("name_ru", "name_uz", "description_ru", "description_uz"):
                if not getattr(self, field, "").strip():
                    errors[field] = "Это поле обязательно для публикации на обоих языках."
            if not self.category_id:
                errors["category"] = "Для публикации необходимо выбрать категорию."
            elif not self.category.is_active:
                errors["category"] = "Для публикации выберите активную категорию."
            if self.pk and not self.images.filter(is_primary=True).exists():
                errors["is_published"] = "Для публикации необходимо выбрать основную фотографию."
            if errors:
                raise ValidationError(errors)

    # Возвращает канонический адрес русской страницы товара.
    def get_absolute_url(self):
        return reverse("catalog:product_detail", kwargs={"language": "ru", "slug": self.slug})


# Хранит фотографию товара и отмечает главную фотографию галереи.
class ProductImage(models.Model):
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="images", verbose_name="Товар"
    )
    image = models.ImageField(
        "Фотография",
        upload_to="products/%Y/%m/",
        validators=[FileExtensionValidator(["jpg", "jpeg", "png", "webp"]), validate_image_size],
    )
    alt_text = models.CharField("Описание фотографии", max_length=200, blank=True)
    is_primary = models.BooleanField("Основная фотография", default=False)
    sort_order = models.PositiveSmallIntegerField("Порядок", default=0)
    created_at = models.DateTimeField("Дата загрузки", auto_now_add=True)

    # Сортирует фотографии и запрещает назначить товару две главные.
    class Meta:
        ordering = ["-is_primary", "sort_order", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["product"], condition=models.Q(is_primary=True), name="one_primary_image_per_product"
            )
        ]
        verbose_name = "фотография"
        verbose_name_plural = "фотографии"

    # Возвращает название связанного товара для админки.
    def __str__(self):
        return f"Фото для: {self.product.name_ru}"

    # Проверяет, уменьшает и сохраняет новые фотографии в формате WebP.
    def save(self, *args, **kwargs):
        old_image_name = None
        if self.pk and self.image and not self.image._committed:
            old_image_name = (
                ProductImage.objects.filter(pk=self.pk)
                .values_list("image", flat=True)
                .first()
            )
        if self.image and not self.image._committed:
            validate_image_size(self.image)
            self.image.open()
            with Image.open(self.image) as source:
                source.load()
                source.thumbnail((1800, 1800), Image.Resampling.LANCZOS)
                optimized = source.convert("RGB") if source.mode not in ("RGB", "RGBA") else source.copy()
                output = BytesIO()
                optimized.save(output, format="WEBP", quality=84, method=6)
            original_name = self.image.name.rsplit(".", 1)[0]
            self.image.save(f"{original_name}.webp", ContentFile(output.getvalue()), save=False)
        with transaction.atomic():
            if self.is_primary:
                ProductImage.objects.filter(product=self.product, is_primary=True).exclude(pk=self.pk).update(is_primary=False)
            super().save(*args, **kwargs)
            Product.objects.filter(pk=self.product_id).update(updated_at=timezone.now())
            if old_image_name and old_image_name != self.image.name:
                transaction.on_commit(lambda: self.image.storage.delete(old_image_name))


# Удаляет файл фотографии после удаления записи из базы данных.
@receiver(post_delete, sender=ProductImage)
def delete_product_image_file(sender, instance, **kwargs):
    if instance.image:
        transaction.on_commit(lambda: instance.image.storage.delete(instance.image.name))

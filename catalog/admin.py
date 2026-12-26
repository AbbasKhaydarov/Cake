from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.forms.models import BaseInlineFormSet
from django.utils import timezone

from .models import Category, Product, ProductImage


admin.site.site_header = "Shirinlahza Cake · Панель управления"
admin.site.site_title = "Shirinlahza Cake"
admin.site.index_title = "Управление магазином"

_get_app_list = admin.site.get_app_list


def _shop_app_list(request, app_label=None):
    app_list = _get_app_list(request, app_label)
    names = {"catalog": "Товары", "auth": "Пользователи"}
    for app in app_list:
        if app["app_label"] in names:
            app["name"] = names[app["app_label"]]
    return app_list


admin.site.get_app_list = _shop_app_list


# Проверяет, что у публикуемого товара выбрана одна главная фотография.
class ProductImageFormSet(BaseInlineFormSet):
    # Проверяет связанные фотографии перед сохранением товара в админке.
    def clean(self):
        super().clean()
        product = self.instance
        if not product.is_published or product.is_deleted:
            return
        primary_count = sum(
            1
            for form in self.forms
            if hasattr(form, "cleaned_data")
            and form.cleaned_data
            and form.cleaned_data.get("is_primary")
            and not form.cleaned_data.get("DELETE")
        )
        if primary_count != 1:
            raise ValidationError("Для публикации выберите ровно одну основную фотографию.")


# Показывает фотографии товара прямо в форме редактирования товара.
class ProductImageInline(admin.TabularInline):
    model = ProductImage
    formset = ProductImageFormSet
    extra = 1
    fields = ("image", "alt_text", "is_primary", "sort_order")
    ordering = ("sort_order", "id")


# Проверяет обязательные данные перед массовой публикацией товаров.
@admin.action(description="Опубликовать выбранные товары")
def publish_products(modeladmin, request, queryset):
    published = []
    errors = []
    for product in queryset:
        product.is_published = True
        try:
            product.full_clean()
        except ValidationError as error:
            errors.append(f"{product.name_ru}: {error.message_dict if hasattr(error, 'message_dict') else error.messages}")
        else:
            published.append(product.pk)
    if published:
        queryset.model.objects.filter(pk__in=published).update(is_published=True, updated_at=timezone.now())
        messages.success(request, f"Опубликовано товаров: {len(published)}.")
    if errors:
        messages.error(request, "Не удалось опубликовать: " + "; ".join(errors))


# Временно убирает выбранные товары из публичного каталога.
@admin.action(description="Скрыть выбранные товары")
def hide_products(modeladmin, request, queryset):
    count = queryset.update(is_published=False, updated_at=timezone.now())
    messages.success(request, f"Скрыто товаров: {count}.")


# Помечает товары удалёнными, сохраняя их данные для восстановления.
@admin.action(description="Переместить выбранные товары в удалённые")
def soft_delete_products(modeladmin, request, queryset):
    count = queryset.update(is_deleted=True, is_published=False, updated_at=timezone.now())
    messages.success(request, f"Перемещено в удалённые: {count}.")


# Снимает отметку удаления и оставляет товары неопубликованными.
@admin.action(description="Восстановить выбранные товары")
def restore_products(modeladmin, request, queryset):
    count = queryset.update(is_deleted=False, is_published=False, updated_at=timezone.now())
    messages.success(request, f"Восстановлено товаров: {count}. Проверьте данные и опубликуйте их отдельно.")


# Настраивает список товаров, поиск, фильтры и фотографии в админке.
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name_ru", "category", "price", "views", "sort_order", "is_published", "is_deleted", "updated_at")
    list_filter = ("is_published", "is_deleted", "category")
    list_editable = ("sort_order",)
    search_fields = ("name_ru", "name_uz", "slug", "description_ru", "description_uz")
    prepopulated_fields = {"slug": ("name_ru",)}
    readonly_fields = ("views", "created_at", "updated_at")
    ordering = ("sort_order", "-created_at")
    inlines = [ProductImageInline]
    actions = (publish_products, hide_products, soft_delete_products, restore_products)

    # Показывает администратору все товары, включая скрытые и удалённые.
    def get_queryset(self, request):
        return Product.objects.all()


# Настраивает создание, поиск и сортировку категорий в админке.
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """Manage the product categories from the Products section."""

    list_display = ("name_ru", "name_uz", "sort_order", "is_active")
    list_editable = ("sort_order", "is_active")
    prepopulated_fields = {"slug": ("name_ru",)}
    search_fields = ("name_ru", "name_uz", "description_ru", "description_uz")


# Даёт администратору редактировать тексты главной страницы.

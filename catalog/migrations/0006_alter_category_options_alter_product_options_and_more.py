# Создано Django 6.1.3 8 декабря 2026 года в 20:00.

import catalog.models
import django.core.validators
import django.db.models.deletion
from django.db import migrations, models


# Создаёт адреса товаров и сохраняет публикацию только для полноценных старых записей.
def prepare_existing_products(apps, schema_editor):
    Product = apps.get_model("catalog", "Product")
    for product in Product.objects.all().iterator():
        product.slug = f"product-{product.pk}"
        required_fields = (
            product.name_ru,
            product.name_uz,
            product.description_ru,
            product.description_uz,
        )
        has_primary = product.images.filter(is_primary=True).exists()
        product.is_published = bool(
            product.is_available
            and
            all(value and value.strip() for value in required_fields)
            and product.category_id
            and product.category.is_active
            and has_primary
        )
        product.save(update_fields=["slug", "is_published"])

    Image = apps.get_model("catalog", "ProductImage")
    product_ids = list(Image.objects.filter(is_primary=True).values_list("product_id", flat=True).distinct())
    for product_id in product_ids:
        primary_ids = list(
            Image.objects.filter(product_id=product_id, is_primary=True)
            .order_by("pk")
            .values_list("pk", flat=True)
        )
        if len(primary_ids) > 1:
            Image.objects.filter(pk__in=primary_ids[1:]).update(is_primary=False)


# Описывает переход схемы базы данных на поля новой версии каталога.
class Migration(migrations.Migration):

    dependencies = [
        ('catalog', '0005_rename_description_product_description_ru_and_more'),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='category',
            options={'ordering': ['sort_order', 'name_ru'], 'verbose_name': 'категория', 'verbose_name_plural': 'категории'},
        ),
        migrations.AlterModelOptions(
            name='product',
            options={'ordering': ['sort_order', '-created_at'], 'verbose_name': 'товар', 'verbose_name_plural': 'товары'},
        ),
        migrations.AlterModelOptions(
            name='productimage',
            options={'ordering': ['-is_primary', 'sort_order', 'id'], 'verbose_name': 'фотография', 'verbose_name_plural': 'фотографии'},
        ),
        migrations.AddField(
            model_name='product',
            name='is_deleted',
            field=models.BooleanField(default=False, editable=False, verbose_name='Удалён'),
        ),
        migrations.AddField(
            model_name='product',
            name='is_published',
            field=models.BooleanField(default=False, verbose_name='Опубликован'),
        ),
        migrations.AddField(
            model_name='product',
            name='slug',
            field=models.SlugField(blank=True, db_index=False, max_length=180, verbose_name='Адрес'),
        ),
        migrations.AddField(
            model_name='product',
            name='sort_order',
            field=models.PositiveSmallIntegerField(default=0, verbose_name='Порядок отображения'),
        ),
        migrations.AddField(
            model_name='product',
            name='updated_at',
            field=models.DateTimeField(auto_now=True, verbose_name='Дата изменения'),
        ),
        migrations.AddField(
            model_name='product',
            name='views',
            field=models.PositiveIntegerField(default=0, editable=False, verbose_name='Просмотры'),
        ),
        migrations.RunPython(prepare_existing_products, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='product',
            name='slug',
            field=models.SlugField(blank=True, max_length=180, unique=True, verbose_name='Адрес'),
        ),
        migrations.RemoveField(
            model_name='product',
            name='is_available',
        ),
        migrations.AlterField(
            model_name='category',
            name='description_ru',
            field=models.TextField(blank=True, verbose_name='Описание на русском'),
        ),
        migrations.AlterField(
            model_name='category',
            name='description_uz',
            field=models.TextField(blank=True, verbose_name='Описание на узбекском'),
        ),
        migrations.AlterField(
            model_name='category',
            name='is_active',
            field=models.BooleanField(default=True, verbose_name='Активна'),
        ),
        migrations.AlterField(
            model_name='category',
            name='name_ru',
            field=models.CharField(max_length=100, verbose_name='Название на русском'),
        ),
        migrations.AlterField(
            model_name='category',
            name='name_uz',
            field=models.CharField(max_length=100, verbose_name='Название на узбекском'),
        ),
        migrations.AlterField(
            model_name='category',
            name='slug',
            field=models.SlugField(max_length=120, unique=True, verbose_name='Адрес'),
        ),
        migrations.AlterField(
            model_name='category',
            name='sort_order',
            field=models.PositiveSmallIntegerField(default=0, verbose_name='Порядок отображения'),
        ),
        migrations.AlterField(
            model_name='product',
            name='category',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='products', to='catalog.category', verbose_name='Категория'),
        ),
        migrations.AlterField(
            model_name='product',
            name='created_at',
            field=models.DateTimeField(auto_now_add=True, verbose_name='Дата создания'),
        ),
        migrations.AlterField(
            model_name='product',
            name='description_ru',
            field=models.TextField(blank=True, verbose_name='Описание на русском'),
        ),
        migrations.AlterField(
            model_name='product',
            name='description_uz',
            field=models.TextField(blank=True, verbose_name='Описание на узбекском'),
        ),
        migrations.AlterField(
            model_name='product',
            name='name_ru',
            field=models.CharField(max_length=150, verbose_name='Название на русском'),
        ),
        migrations.AlterField(
            model_name='product',
            name='name_uz',
            field=models.CharField(blank=True, max_length=150, verbose_name='Название на узбекском'),
        ),
        migrations.AlterField(
            model_name='product',
            name='price',
            field=models.DecimalField(decimal_places=2, max_digits=12, validators=[django.core.validators.MinValueValidator(0)], verbose_name='Цена, сум'),
        ),
        migrations.AlterField(
            model_name='productimage',
            name='alt_text',
            field=models.CharField(blank=True, max_length=200, verbose_name='Описание фотографии'),
        ),
        migrations.AlterField(
            model_name='productimage',
            name='created_at',
            field=models.DateTimeField(auto_now_add=True, verbose_name='Дата загрузки'),
        ),
        migrations.AlterField(
            model_name='productimage',
            name='image',
            field=models.ImageField(upload_to='products/%Y/%m/', validators=[django.core.validators.FileExtensionValidator(['jpg', 'jpeg', 'png', 'webp']), catalog.models.validate_image_size], verbose_name='Фотография'),
        ),
        migrations.AlterField(
            model_name='productimage',
            name='is_primary',
            field=models.BooleanField(default=False, verbose_name='Основная фотография'),
        ),
        migrations.AlterField(
            model_name='productimage',
            name='product',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='images', to='catalog.product', verbose_name='Товар'),
        ),
        migrations.AlterField(
            model_name='productimage',
            name='sort_order',
            field=models.PositiveSmallIntegerField(default=0, verbose_name='Порядок'),
        ),
        migrations.AddConstraint(
            model_name='productimage',
            constraint=models.UniqueConstraint(condition=models.Q(('is_primary', True)), fields=('product',), name='one_primary_image_per_product'),
        ),
    ]

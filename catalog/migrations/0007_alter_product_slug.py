# Создано Django 6.1.3 8 декабря 2026 года в 20:03.

from django.db import migrations, models


# Включает поддержку кириллических адресов товаров.
class Migration(migrations.Migration):

    dependencies = [
        ('catalog', '0006_alter_category_options_alter_product_options_and_more'),
    ]

    operations = [
        migrations.AlterField(
            model_name='product',
            name='slug',
            field=models.SlugField(allow_unicode=True, blank=True, max_length=180, unique=True, verbose_name='Адрес'),
        ),
    ]

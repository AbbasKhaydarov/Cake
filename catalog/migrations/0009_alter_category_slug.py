# Создано Django 6.1.3 8 декабря 2026 года в 20:12.

from django.db import migrations, models


# Включает поддержку кириллических адресов категорий.
class Migration(migrations.Migration):

    dependencies = [
        ('catalog', '0008_sitecontent'),
    ]

    operations = [
        migrations.AlterField(
            model_name='category',
            name='slug',
            field=models.SlugField(allow_unicode=True, blank=True, max_length=120, unique=True, verbose_name='Адрес'),
        ),
    ]

# Создано Django 6.1.3 8 декабря 2026 года в 20:04.

from django.db import migrations, models


# Создаёт начальные тексты главной страницы при установке обновления.
def create_default_site_content(apps, schema_editor):
    SiteContent = apps.get_model("catalog", "SiteContent")
    SiteContent.objects.get_or_create(pk=1)


# Создаёт таблицу для редактируемого содержимого главной страницы.
class Migration(migrations.Migration):

    dependencies = [
        ('catalog', '0007_alter_product_slug'),
    ]

    operations = [
        migrations.CreateModel(
            name='SiteContent',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('hero_title_ru', models.CharField(default='Вкус, который запоминается', max_length=180, verbose_name='Заголовок главной на русском')),
                ('hero_title_uz', models.CharField(default='Yodda qoladigan ta’m', max_length=180, verbose_name='Заголовок главной на узбекском')),
                ('hero_text_ru', models.TextField(default='Авторские торты ручной работы для тёплых встреч и важных дат.', verbose_name='Текст главной на русском')),
                ('hero_text_uz', models.TextField(default='Muhim kunlaringiz uchun qo‘lda tayyorlangan tortlar.', verbose_name='Текст главной на узбекском')),
                ('about_ru', models.TextField(default='Выслушаем ваши пожелания и приготовим торт специально для вашего события.', verbose_name='Блок «О нас» на русском')),
                ('about_uz', models.TextField(default='Sizning xohishingizni eshitamiz va har bir tortni alohida tayyorlaymiz.', verbose_name='Блок «О нас» на узбекском')),
            ],
            options={
                'verbose_name': 'содержание главной страницы',
                'verbose_name_plural': 'содержание главной страницы',
            },
        ),
        migrations.RunPython(create_default_site_content, migrations.RunPython.noop),
    ]

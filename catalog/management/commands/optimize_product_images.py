from datetime import datetime
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from catalog.models import ProductImage


# Команда сохраняет загруженные фотографии в одном формате WebP.
class Command(BaseCommand):
    help = "Оптимизировать старые фотографии товаров и преобразовать их в WebP"

    # Добавляет режим предварительного просмотра без изменения файлов.
    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Показать количество фотографий для конвертации без изменений",
        )

    # Архивирует исходники, конвертирует изображения и обновляет записи в базе.
    def handle(self, *args, **options):
        photos = [
            photo
            for photo in ProductImage.objects.select_related("product").order_by("pk")
            if Path(photo.image.name).suffix.lower() != ".webp"
        ]
        if not photos:
            self.stdout.write(self.style.SUCCESS("Все фотографии уже сохранены в WebP."))
            return

        self.stdout.write(f"Найдено фотографий для конвертации: {len(photos)}.")
        if options["dry_run"]:
            self.stdout.write("Предварительный просмотр завершён. Файлы не изменены.")
            return

        backup_directory = settings.BASE_DIR / "backups"
        backup_directory.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup_path = backup_directory / f"product-images-before-webp-{timestamp}.zip"

        try:
            with ZipFile(backup_path, "w", compression=ZIP_DEFLATED) as archive:
                for photo in photos:
                    with photo.image.open("rb") as source:
                        archive.writestr(photo.image.name, source.read())

            with transaction.atomic():
                for photo in photos:
                    original_name = photo.image.name
                    with photo.image.open("rb") as source:
                        uploaded_name = Path(original_name).name
                        photo.image = ContentFile(source.read(), name=uploaded_name)
                    photo.save(update_fields=["image"])
        except Exception as error:
            raise CommandError(
                f"Конвертация остановлена. Архив исходных фото находится здесь: {backup_path}. Причина: {error}"
            ) from error

        self.stdout.write(self.style.SUCCESS(f"Готово. Исходники сохранены в архиве: {backup_path}"))

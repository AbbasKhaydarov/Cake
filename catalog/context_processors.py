from django.conf import settings
from .models import SiteContent


# Передаёт общие настройки сайта и Telegram во все шаблоны.
def site_settings(request):
    return {
        "telegram_username": settings.TELEGRAM_USERNAME,
        "site_content": SiteContent.objects.first(),
    }

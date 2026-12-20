# Развёртывание Shakhzoda's_cake на Linux VPS

## Подготовка

1. Установите Docker Engine и плагин Docker Compose на сервере.
2. Скопируйте проект на VPS и перейдите в его папку.
3. Создайте файл окружения из примера: `cp .env.example .env`.
4. Откройте `.env` и задайте длинный случайный `DJANGO_SECRET_KEY`, надёжный `POSTGRES_PASSWORD`, домен, адреса CSRF и имя пользователя Telegram. Ключ можно создать командой `python -c "import secrets; print(secrets.token_urlsafe(64))"`.
5. На первом запуске оставьте `DJANGO_SECURE_SSL_REDIRECT=0`: сертификат HTTPS ещё не получен.
6. Направьте DNS-записи домена на IP VPS и откройте входящие порты 80 и 443.

## Первый запуск

```sh
docker compose up -d --build
docker compose exec web python manage.py createsuperuser
```

Проверьте доступность сайта по HTTP и войдите в `/admin/`. Миграции и статические файлы применяются при запуске контейнера `web`.

## HTTPS

Получите сертификат, подставив свой домен и адрес электронной почты:

```sh
docker compose run --rm certbot certonly --webroot -w /var/www/certbot -d your-domain.example -d www.your-domain.example --email you@example.com --agree-tos --no-eff-email
```

Замените `YOUR_DOMAIN` в `deploy/nginx-https.conf` на домен. В `docker-compose.yml` поменяйте подключаемый файл Nginx на `./deploy/nginx-https.conf:/etc/nginx/conf.d/default.conf:ro` и добавьте порт `443:443` к сервису `nginx`. В `.env` установите `DJANGO_SECURE_SSL_REDIRECT=1`, после чего выполните:

```sh
docker compose up -d
```

Сертификат Let’s Encrypt нужно обновлять автоматически. Для ручной проверки обновления выполните `docker compose run --rm certbot renew`, затем перезагрузите Nginx командой `docker compose exec nginx nginx -s reload`.

## Резервное копирование

Скрипт `deploy/backup.sh` создаёт сжатый SQL-дамп PostgreSQL и архив фотографий в папке `backups`:

```sh
BACKUP_DIR=/opt/shaxzoda-backups bash deploy/backup.sh
```

Добавьте эту команду в системный планировщик `cron` для ежедневного запуска. Копируйте резервные файлы с VPS на отдельное хранилище. Для восстановления сначала сохраните текущие данные, затем импортируйте SQL-дамп в контейнер PostgreSQL и распакуйте архив фотографий в том медиафайлов.

Пример расписания находится в `deploy/maintenance.cron`. Перед установкой замените путь `/opt/shaxzoda-cake` на фактическую папку проекта. Для установки расписания используйте `crontab -e` и добавьте строки из этого файла.

## Медиафайлы

Загруженные фотографии хранятся в постоянном Docker-томе `media_data`; статические файлы сайта — в `static_data`. Скрипт резервного копирования сохраняет фотографии отдельным архивом.

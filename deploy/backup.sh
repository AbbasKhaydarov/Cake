#!/usr/bin/env bash
set -euo pipefail

backup_dir="${BACKUP_DIR:-./backups}"
timestamp="$(date -u +%Y-%m-%d_%H-%M-%S)"
mkdir -p "$backup_dir"
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' \
    | gzip > "$backup_dir/database_$timestamp.sql.gz"
docker compose exec -T web tar -cf - -C /app/media . \
    | gzip > "$backup_dir/media_$timestamp.tar.gz"
printf 'Созданы резервные копии базы и фотографий в папке: %s\n' "$backup_dir"

#!/bin/bash
# docker-entrypoint.sh

set -e

echo "Waiting for database to be ready..."
sleep 2

echo "Applying database migrations..."
python manage.py makemigrations --noinput
python manage.py migrate --noinput

echo "Creating superuser if not exists..."
python manage.py shell << EOF
from django.contrib.auth import get_user_model
User = get_user_model()
if not User.objects.filter(username='admin').exists():
    User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
    print("✓ Superuser created: admin / admin123")
else:
    print("✓ Superuser already exists")
EOF

# Опционально: collectstatic только если не в режиме DEBUG
if [ "$DEBUG" = "0" ]; then
    echo "Collecting static files..."
    python manage.py collectstatic --noinput
else
    echo "Skipping collectstatic in DEBUG mode"
fi

echo "Starting server..."
exec python manage.py runserver 0.0.0.0:8000
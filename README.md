# Medical Terminology Service

Сервис терминологии для хранения справочников и их версий с REST API.

## Требования

- Python >= 3.10
- Django >= 4.1
- SQLite

## Запуск

docker build -t medical_directory .

docker run -d -p 8000:8000 --name medical_directory medical_directory

docker logs -f medical_directory

API: http://localhost:8000/api/refbooks/

Swagger: http://localhost:8000/swagger/

Admin: http://localhost:8000/admin/ (admin/admin123)

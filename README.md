```markdown
# News CRUD API (FastAPI + SQLAlchemy + Alembic + PostgreSQL/SQLite)

## TL;DR
CRUD API со следующими сущностями: **User**, **News**, **Comment**. Новости могут создавать **только верифицированные пользователи**. Есть миграции на создание таблиц и на загрузку мок-данных. Поддерживается как PostgreSQL, так и SQLite.

## 🚀 Быстрый старт

### Вариант 1: С PostgreSQL (рекомендуется)

#### 1) Запуск Postgres через Docker
```bash
docker compose up -d db
```

#### 2) Создать и активировать venv, установить зависимости
```bash
python -m venv venv

# Windows:
venv\Scripts\activate
# Linux/MacOS:
source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env  
```

#### 3) Применить миграции
```bash
alembic upgrade head
```

#### 4) Запустить приложение
```bash
uvicorn app.main:app --reload
# сервис слушает http://127.0.0.1:8000
```

### Вариант 2: С SQLite (для быстрого старта)

#### 1) Создать и активировать venv
```bash
python -m venv venv
source venv/bin/activate 
```

#### 2) Установить зависимости
```bash
pip install -r requirements.txt
cp .env.example .env
```

#### 3) Применить миграции
```bash
alembic upgrade head
```

#### 4) Запустить приложение
```bash
uvicorn app.main:app --reload
```

## 📊 Модели данных

### ER-диаграмма
```
┌─────────────┐       ┌─────────────┐       ┌───────────────┐
│   User      │       │   News      │       │   Comment     │
├─────────────┤       ├─────────────┤       ├───────────────┤
│ id          │1    * │ id          │1    * │ id            │
│ name        │───────│ author_id   │───────│ news_id       │
│ email       │       │ title       │       │ author_id     │
│ is_verified │       │ content(JSON)│      │ text          │
│ avatar_url  │       │ cover_url   │       │ publication_  │
│ registration│       │ publication_│       │   date        │
│   _date     │       │   date      │       └───────────────┘
└─────────────┘       └─────────────┘
         │                     *
         │                     │
         *                     │
    ┌───────────────┐          │
    │   Comment     │──────────┘
    │   author_id   │
    └───────────────┘
```

### Поля моделей
- **User**: `id, name, email (unique), registration_date, is_verified, avatar_url`
- **News**: `id, title, content (JSON), publication_date, author_id (FK users.id), cover_url`
- **Comment**: `id, text, publication_date, news_id (FK news.id), author_id (FK users.id)`

## 🔗 API Endpoints

### Health Check
```bash
curl -s http://127.0.0.1:8000/health
```

### Users

#### Создать пользователя
```bash
curl -s -X POST "http://127.0.0.1:8000/api/v1/users/" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Alice",
    "email": "alice@example.com",
    "avatar_url": "https://example.com/avatar.jpg"
  }'
```

#### Получить всех пользователей
```bash
curl -s "http://127.0.0.1:8000/api/v1/users/"
```

#### Получить пользователя по ID
```bash
curl -s "http://127.0.0.1:8000/api/v1/users/1"
```

#### Обновить пользователя
```bash
curl -s -X PUT "http://127.0.0.1:8000/api/v1/users/1" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Alice Updated",
    "is_verified": true
  }'
```

#### Удалить пользователя
```bash
curl -i -X DELETE "http://127.0.0.1:8000/api/v1/users/1"
```

### News

#### Создать новость (только верифицированные авторы)
```bash
curl -s -X POST "http://127.0.0.1:8000/api/v1/news/?author_id=1" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Breaking News",
    "content": {
      "blocks": [
        {"type": "header", "text": "Важная новость"},
        {"type": "paragraph", "text": "Текст новости..."}
      ]
    },
    "cover_url": "https://example.com/cover.jpg"
  }'
```

#### Получить все новости
```bash
curl -s "http://127.0.0.1:8000/api/v1/news/"
```

#### Получить новость по ID
```bash
curl -s "http://127.0.0.1:8000/api/v1/news/1"
```

#### Обновить новость
```bash
curl -s -X PUT "http://127.0.0.1:8000/api/v1/news/1" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Updated News Title"
  }'
```

#### Удалить новость (удалит и все комментарии)
```bash
curl -i -X DELETE "http://127.0.0.1:8000/api/v1/news/1"
```

### Comments

#### Создать комментарий
```bash
curl -s -X POST "http://127.0.0.1:8000/api/v1/comments/?news_id=1&author_id=2" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Отличная новость!"
  }'
```

#### Получить все комментарии
```bash
curl -s "http://127.0.0.1:8000/api/v1/comments/"
```

#### Получить комментарий по ID
```bash
curl -s "http://127.0.0.1:8000/api/v1/comments/1"
```

#### Обновить комментарий
```bash
curl -s -X PUT "http://127.0.0.1:8000/api/v1/comments/1" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Обновленный комментарий"
  }'
```

#### Удалить комментарий
```bash
curl -i -X DELETE "http://127.0.0.1:8000/api/v1/comments/1"
```

## 🏗️ Архитектура

```
lab1_Suleimanov_R_R/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── database/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── session.py
│   │   └── repositories/
│   │       ├── __init__.py
│   │       ├── base.py
│   │       ├── users.py
│   │       ├── news.py
│   │       └── comments.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── news.py
│   │   └── comment.py
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── news.py
│   │   └── comment.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── dependencies.py
│   │   ├── users.py
│   │   ├── news.py
│   │   └── comments.py
│   └── services/
│       ├── __init__.py
│       ├── user_service.py
│       ├── news_service.py
│       └── comment_service.py
├── migrations/
│   ├── versions/
│   └── env.py
├── alembic.ini
├── requirements.txt
├── docker-compose.yml
├── Dockerfile
└── README.md

## ✅ Проверка

### Ручная проверка через curl/Postman
Все endpoints возвращают стандартные HTTP коды:
- `200` - успешный запрос
- `201` - создан новый ресурс
- `400` - ошибка валидации
- `403` - доступ запрещен (создание новости неверифицированным пользователем)
- `404` - ресурс не найден

### Автоматическая документация
- **Swagger UI**: http://127.0.0.1:8000/docs
- **ReDoc**: http://127.0.0.1:8000/redoc

## 📋 Заметки по требованиям

- **Python 3.10+**
- **Библиотеки**: FastAPI, SQLAlchemy, Alembic, psycopg2-binary, pydantic
- **СУБД**: PostgreSQL (рекомендуется) или SQLite (для разработки)
- **Контент новости**: хранится как JSON для поддержки сложной структуры
- **Каскадное удаление**: комментарии автоматически удаляются при удалении новости

## 🔧 Миграции базы данных

### Существующие миграции
1. **001_initial_tables.py** - создание таблиц пользователей, новостей и комментариев
2. **002_add_mock_data.py** - добавление тестовых данных

### Создание новой миграции при изменении моделей
```bash
alembic revision --autogenerate -m "Описание изменений"
alembic upgrade head
```

### Откат миграции
```bash
alembic downgrade -1
```

## 🎯 Особенности реализации

- **Repository Pattern** - абстракция для легкой смены БД (SQLAlchemy → MongoDB)
- **Dependency Injection** - FastAPI зависимости для работы с БД
- **Pydantic Validation** - строгая валидация входных данных
- **Cascade Deletes** - автоматическое удаление зависимых сущностей
- **JSON Content** - поддержка структурированного контента в новостях

## 📝 Создание приватного репозитория в организации `itmo-webdev`

```bash
git init
git remote add origin https://github.com/itmo-webdev/lab1_Suleimanov_R_R.git
git add .
git commit -m "Initial commit: FastAPI News CRUD API"
git push -u origin main
```

## 🐳 Docker Support (опционально)

Полный запуск через Docker Compose:
```bash
docker compose up -d
```

Сервисы:
- **web** - FastAPI приложение на порту 8000
- **db** - PostgreSQL база данных на порту 5432

---

**Разработано: Кокорин Н.Р.**


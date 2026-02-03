# Agricultural Fields API - REST API для управління сільськогосподарськими полями

REST API для управління геопросторовими даними сільськогосподарських полів з фокусом на високу продуктивність геопросторових запитів.

---

## 🚀 Features

- Створення та отримання інформації про сільськогосподарські поля
- Геопросторовий пошук полів за координатами точки (CORE функціональність)
- Фільтрація полів за культурою, власником та площею
- Пагінація результатів з метаданими
- Валідація геометрії (замкнутість полігону, відсутність самоперетинів)
- Автоматичний розрахунок площі через PostGIS
- Підтримка overlapping полів
- Performance: **3-5ms на 100k записів** завдяки GIST індексу

---

## 🧰 Prerequisites

- Docker & Docker Compose
- Git
- Python 3.12+ (опціонально для локального запуску)

---

## 📥 Завантаження проєкту

### Git Clone
```bash
git clone https://github.com/DVikhtiuk/polygon-challenge.git
cd polygon-challenge
```


## 🐳 Запуск через Docker Compose

### 1. Set Up Environment Variables

Створіть `.env` файл:
```env
# DB
DB_NAME=polygon_challenge_db
DB_HOST=localhost
DB_PORT=5432
DB_USER=postgres
DB_PASSWORD=postgres

# FastAPI APP
APP_HOST=localhost
APP_PORT=8000

```

### 2. Start All Services
```bash
docker-compose up -d
```

Це запустить:
- PostgreSQL 14 з PostGIS 3.4
- База даних буде доступна на порту 5432


### 3. Seed Database (100,000 fields)
```bash
python scripts/seed_data.py
```

Це згенерує:
- 100,000 реалістичних полів за ~2-3 хвилини
- 10 регіонів України (Kyiv, Lviv, Kharkiv, etc.)
- 9 типів культур (Пшениця, Кукурудза, Соняшник)
- GIST індекс для швидкого геопошуку



API буде доступний на [http://localhost:8000](http://localhost:8000)


---

## 📄 API Documentation

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### Key Endpoints

**POST** `/api/fields` - Створити поле

**GET** `/api/fields` - Список полів з фільтрацією

**GET** `/api/fields/{id}` - Отримати поле за ID

**GET** `/api/fields/find-by-point` - Знайти поля за координатами (CORE endpoint, ~3-5ms)

---

## 📦 Project Structure
```plaintext
polygon-challenge/
├── app/
│   ├── api/                  # API route definitions
│   ├── models/               # SQLAlchemy models
│   ├── repositories/         # Data access layer
│   ├── services/             # Business logic
│   ├── schemas/              # Pydantic models
│   ├── utils/                # Validators
│   ├── exc.py                # Custom exceptions
│   ├── database.py           # DB connection
│   └── main.py               # Entry point
├── alembic/                  # Database migrations
├── scripts/
│   └── seed_data.py          # Generate 100k fields
│   
├── docker-compose.yml        # PostgreSQL + PostGIS
├── requirements.txt          # Python dependencies
└── README.md                 # Documentation
```

---


## 🎯 Architectural Decisions

### Денормалізація (crop, owner)

Зберігаємо crop та owner як VARCHAR замість foreign keys.

**Rationale:**
- Фокус на геопросторових оптимізаціях (core requirement)
- Простіші запити без JOIN
- Adequate для MVP scope

**Production improvement:** Нормалізувати в окремі таблиці з FK

### Case-sensitive LIKE

Використовуємо LIKE замість ILIKE для prefix search.

**Rationale:**
- Використовує стандартний B-tree індекс
- Не потрібен спеціальний text_pattern_ops індекс

### Exception Handling via Decorator

Централізована обробка помилок через `@handle_exceptions` decorator.

**Benefits:**
- DRY principle
- Consistent error responses
- 3 lines замість 20+ в кожному endpoint

---

## 🔧 Technology Stack

- **Backend:** FastAPI 0.104+
- **Database:** PostgreSQL 14 + PostGIS 3.4
- **ORM:** SQLAlchemy 2.0 (async)
- **Migrations:** Alembic
- **Validation:** Pydantic v2
- **Container:** Docker, docker-compose
- **Python:** 3.12+

---


## 📝 License

MIT License

---

## 👨‍💻 Author

**Дмитро Віхтюк** - Middle Python Developer

**Key achievements:**
- Геопросторовий пошук: 3-5ms на 100k records
- GIST index optimization: 200x speedup
- Parallel processing: 1000 fields/sec
- Clean Architecture з Repository Pattern
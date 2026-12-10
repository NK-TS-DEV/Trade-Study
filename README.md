# Trade&Study — Навчальна Крипто-Платформа

**Trade&Study** — це сучасний веб-сервіс, розроблений на FastAPI. Він допомагає трейдерам-початківцям розбиратися в крипторинку за допомогою технічного аналізу, автоматизованих стратегій, розумних сповіщень у реальному часі та інтегрованого штучного інтелекту (AI).

---

##  Основний Функціонал

1. **Ринкові дані в реальному часі:** Інтеграція з **Binance API** для отримання актуальних цін, добових максимумів/мінімумів та обсягів торгів.
2. **Технічні стратегії (Strategy Engine):** Фоновий прорахунок популярних індикаторів (**RSI**, **MACD**) через Celery Worker та генерація торгових сигналів (`BUY` / `SELL` / `HOLD`).
3. **Розумні сповіщення (WebSockets + Redis):** Миттєві WebSocket-пуші про зміну сигналів стратегій та досягнення користувацьких лімітів цін (Price Alerts).
4. **AI-Асистент (GPT/Gemini):** Генерація персоналізованих порад та розбору ринкової ситуації для кожної монети.
5. **Інформаційний фон:** Агрегація актуальних новин криптосвіту з **CryptoPanic API** з автоматичною прив'язкою до конкретних монет.

---

## Технологічний Стек

* **Backend:** FastAPI (Python 3.11+, асинхронність, SQLAlchemy, Uvicorn)
* **Database:** PostgreSQL (основне сховище даних)
* **Caching & Real-Time:** Redis (брокер для Celery + Pub/Sub для WebSocket-повідомлень та кешування відповідей AI)
* **Background Tasks:** Celery + Celery Beat (планувальник для періодичного оновлення цін, розрахунку стратегій та парсингу новин)
* **AI Integration:** OpenAI API / Gemini API (аналіз ринкових метрик)
* **External APIs:** Binance API (ціни), NewsAPI / CryptoPanic (новини)

---

##  База Даних (ERD)

База даних  складається з наступних сутностей:

* **User:** Дані користувачів (id, email, password_hash, активність, дата створення).
* **Coin:** Актуальна інформація про монети з Binance (тикер, поточна ціна, high/low, добовий обсяг).
* **Sub_Coin:** Зв'язуюча таблиця для підписок користувачів на актив, яка також містить налаштування кастомних цінових алертів (`target_price`, `alert_condition`, `is_alert_active`).
* **Strategy:** Лог розрахунків технічного аналізу (RSI, MACD) та сигналів для кожної монети за часовими мітками (історія для графіків).
* **News:** Агреговані новини, прив'язані до конкретних монет (унікальність за `url`).
* **Notification:** Історія надісланих користувачеві пушів (зі статусом `is_read`).

---

## Архітектура Бєкенда (Слой Сервісів / UML)

У проекті реалізовано патерн **Service Layer**. Бізнес-логіка додатка повністю відокремлена від декларативних моделей бази даних,
що забезпечує високу тестируемость та відповідність принципам SOLID.

*   **UserService:** Реєстрація, авторизація (JWT) та безпека (хешування паролів).
*   **CoinService:** Отримання списків криптовалют та синхронізація поточних котирувань через Binance API.
*   **StrategyService:** Математичний движок платформи. Розрахунок `RSI`, `MACD` на основі історичних свічок та винесення торгового вердикту.
*   **SubCoinService:** Обробка підписок та перевірка поточних цін на пробиття користувацьких лімітів (`check_and_trigger_alerts`).
*   **NewsService:** Парсинг зовнішніх новин, фільтрація дублікатів.
*   **NotificationService:** Запис подій у БД та миттєвий пуш у WebSocket-канали через Redis Pub/Sub.
*   **AIService:** Оркестратор аналітики. Збирає агреговані дані (`Coin`, `Strategy`, `News`), формує промпт для LLM і кешує відповіді у Redis (TTL 15-30 хв).

---

##  API Ендпоінти (RESTful & WebSockets)

Додаток надає чіткий REST API, задокументований через вбудований Swagger UI (`/docs`). Захищені роути вимагають передачі JWT-токена в заголовку `Authorization`.

### Користувачі (`/api/users`)
*   `POST /api/users/register` — Реєстрація нового користувача.
*   `POST /api/users/login` — Авторизація користувача (отримання JWT).
*   `GET /api/users/me` — Отримання профілю.

### Криптовалюти (`/api/coins`)
*   `GET /api/coins` — Список монет з їхніми цінами.
*   `GET /api/coins/{symbol}` — Детальна інформація про монету (наприклад, `BTC`).
*   `GET /api/coins/{symbol}/strategy` — Історія індикаторів та сигналів.
*   `GET /api/coins/{symbol}/news` — Останні новини по монеті.

### AI Аналітика (`/api/ai`)
*   `GET /api/ai/advice/{symbol}` — Генерація або отримання з Redis-кешу персоналізованої поради від AI на основі комплексного аналізу.

###  Алерти (`/api/alerts`)
*   `POST /api/alerts/follow/{symbol}` — Підписатися на монету.
*   `DELETE /api/alerts/unfollow/{symbol}` — Відписатися від монети.
*   `POST /api/alerts/price` — Створення цінового алерта (`target_price` та `alert_condition`).

###  Сповіщення (`/api/notifications`)
*   `GET /api/notifications` — Історія сповіщень.
*   `PATCH /api/notifications/{id}/read` — Відмітити як прочитане.
*   **`WS /ws/notifications`** — **WebSocket-з'єднання** для миттєвих сповіщень.

---

## Запуск

### Перший раз

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
[ -f .env ] || cp .env.example .env   
```

Заповни в `.env` секрети: `SECRET_KEY`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `COIN_MARKET_CAP`
(звідки їх взяти — у коментарях `.env.example`).

```bash
docker compose up -d                   # Postgres і Redis
python -m alembic upgrade head         # створює схему БД
```

### Щоразу

У новому терміналі спершу активуй venv — у підказці має з'явитися `(.venv)`.

```bash
source .venv/bin/activate
docker compose up -d
python -m alembic upgrade head         # якщо з'явились нові міграції
python -m uvicorn app.main:app --reload
```

### Якщо база створювалась через `create_all`

Перша міграція впаде на `relation "coins" already exists`. Варіанти:

- `docker compose down -v` і все з нуля (дані в базі зникнуть);
- `python -m alembic stamp head` — позначити поточну схему як актуальну без запуску міграцій.

## Тести

Тести працюють на окремій базі `<POSTGRES_DB>_test`: якщо в назві бази немає `test`, conftest відмовиться стартувати.
Compose створює лише `POSTGRES_DB`, тож тестову базу треба створити один раз:

```bash
docker compose exec db createdb -U postgres trade_study_test
```

Запуск:

```bash
python -m pytest
```


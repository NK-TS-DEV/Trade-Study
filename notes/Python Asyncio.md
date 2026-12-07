---
date: 2026-12-04
tags: [python, asyncio, async, coroutine, event-loop, celery, fastapi]
status: learning
---

# Python Asyncio: корутини, event loop, await

**Related:** [[Fast asyncio event loop]] (uvloop), [[BackgroundTasks]], [[fastapi_sqlmodel_async_sqlalchemy]], [[sqlalchemy_orm_declarativebase_asyncsession]], [[2026-12-04-migration-sqlite-to-postgres]]

## 📌 TL;DR

- **Асинхронність ≠ паралельність.** Код виконується в **одному потоці**, але поки одна задача **чекає** (мережа, БД, диск), інша може працювати.
- **Корутина** — функція, яку можна **поставити на паузу** (на `await`) і потім **продовжити** з того ж місця.
- **Event loop** — «диспетчер», який вирішує, яку корутину зараз продовжити.
- **`await`** — це місце, де корутина каже: «я чекаю, loop, віддаю керування комусь іншому».
- Корисно для **I/O-bound** задач (HTTP, БД, Redis). Для **CPU-bound** (математика, обробка картинок) — марно.

---

## 1. Аналогія: кухар

**Синхронний кухар:** поставив воду кипіти → стоїть і дивиться на каструлю 10 хв → потім ріже овочі.

**Асинхронний кухар:** поставив воду → **поки кипить**, ріже овочі → вода закипіла → повернувся до неї.

Кухар один (один потік). Він не робить дві речі **одночасно** — він просто **не стоїть без діла**, поки щось чекає.

- Кухар = **event loop**
- Кожна страва = **корутина**
- «Поставив і пішов» = **`await`**

---

## 2. Звичайна функція vs корутина

```python
def sync_func():
    return 42

async def async_func():
    return 42

sync_func()     # → 42                 (виконалась одразу)
async_func()    # → <coroutine object>  (НЕ виконалась!)
```

> [!important] Ключова думка
> `async def` — це **функція-корутина**. Її виклик **не виконує тіло**, а лише створює **об'єкт корутини** — «відкладену роботу».
> Щоб тіло виконалось, корутину треба **запустити**: через `await` (з іншої корутини) або через event loop (`asyncio.run`).

```python
import asyncio

async def async_func():
    return 42

result = asyncio.run(async_func())   # → 42
```

Якщо забути `await`:
```
RuntimeWarning: coroutine 'async_func' was never awaited
```

---

## 3. Що робить `await`

```python
async def fetch_user():
    print("1. йду в БД")
    user = await db.get_user(1)   # ← пауза. Loop може виконувати інші корутини
    print("3. отримав юзера")
    return user
```

`await X` означає:
1. Запусти `X`.
2. Якщо `X` ще не готовий (чекає мережу) — **постав мене на паузу** і віддай керування loop'у.
3. Коли `X` готовий — loop **продовжить** мене з цього рядка.

> [!note] Правила
> - `await` можна писати **тільки всередині `async def`**.
> - `await`-ити можна тільки **awaitable**: корутини, `Task`, `Future`.
> - Між двома `await` код корутини виконується **без перерви** — ніхто не вклиниться.

---

## 4. Event loop

Event loop — це нескінченний цикл, приблизно такий:

```
поки є задачі:
    взяти задачу, яка готова продовжитись
    виконати її до наступного await
    якщо вона чекає I/O — запам'ятати, на що чекає
    спитати ОС (epoll): «які сокети вже готові?» → розбудити відповідні задачі
```

- `asyncio.run(main())` — **створює новий loop**, виконує `main()` до кінця, **закриває loop**.
- В одному потоці може бути **тільки один запущений loop**.
- Хто «володіє» loop'ом:
  - **FastAPI** → loop створює **uvicorn**, тому `async def`-ендпоінти просто працюють.
  - **Celery** → loop **ніхто не створює**, тому треба `asyncio.run(...)` вручну.
  - **Скрипт** → ти сам через `asyncio.run(main())`.

---

## 5. Конкурентність: `gather` і `create_task`

Одне лише `await` **не дає** швидкості — воно чекає послідовно:

```python
async def main():
    a = await fetch("url1")   # 1 сек
    b = await fetch("url2")   # 1 сек
    # разом: 2 сек — послідовно!
```

Щоб задачі чекали **одночасно**, їх треба запустити разом:

```python
async def main():
    a, b = await asyncio.gather(fetch("url1"), fetch("url2"))
    # разом: ~1 сек
```

або через `Task`:

```python
async def main():
    t1 = asyncio.create_task(fetch("url1"))  # вже запланована на виконання
    t2 = asyncio.create_task(fetch("url2"))
    a = await t1
    b = await t2
```

| Що | Що робить |
|---|---|
| `await coro()` | Виконати й дочекатись. Послідовно |
| `asyncio.create_task(coro())` | Запланувати у фоні, отримати `Task` |
| `asyncio.gather(c1, c2, ...)` | Запустити кілька разом, дочекатись усіх |
| `asyncio.wait_for(coro, timeout)` | Дочекатись з таймаутом |
| `asyncio.TaskGroup()` (3.11+) | Як `gather`, але якщо одна впала — скасовує решту |

---

## 6. Головна пастка: блокуючий код

Event loop **один**. Якщо корутина робить щось **синхронне і довге** — вона **блокує весь loop**, і всі інші запити стоять.

```python
async def bad():
    time.sleep(5)              # ❌ блокує весь сервер на 5 сек
    requests.get(url)          # ❌ синхронний HTTP — теж блокує

async def good():
    await asyncio.sleep(5)     # ✅ віддає керування
    async with httpx.AsyncClient() as c:
        await c.get(url)       # ✅ async HTTP
```

| Блокує ❌ | Async-аналог ✅ |
|---|---|
| `time.sleep` | `asyncio.sleep` |
| `requests` | `httpx.AsyncClient`, `aiohttp` |
| `psycopg2` | `asyncpg` (`postgresql+asyncpg://`) |
| `Session` SQLAlchemy | `AsyncSession` |
| `redis` | `redis.asyncio` |
| `open()` для великих файлів | `aiofiles` |

Якщо async-версії немає — винеси в потік:
```python
result = await asyncio.to_thread(sync_heavy_func, arg)
```

> [!tip] FastAPI-хитрість
> Якщо ендпоінт оголошено як **`def`** (не `async def`), FastAPI сам запускає його в **threadpool** — блокуючий код там безпечний.
> Якщо **`async def`** — він виконується прямо в loop, і блокуючий виклик всередині гальмує **весь** сервер.

---

## 7. `async with` і `async for`

Те саме, що `with`/`for`, але вхід/вихід/наступний елемент — теж корутини (можуть чекати I/O).

```python
async with async_session_maker() as session:   # відкриття/закриття сесії — async
    result = await session.execute(select(Coin))

async for row in stream:                         # кожен наступний елемент — await
    ...
```

---

## 8. Практика з проєкту Trade&Study

### Celery-задача (`app/modules/coins/tasks.py`)

```python
async def _run_sync(limit: int, convert: str) -> int:
    engine = create_async_engine(settings.DATABASE_URL)   # engine створюється В ЦЬОМУ loop
    ...
    try:
        async with session_maker() as session:
            ...
            return await service.sync_top(limit=limit, convert=convert)
    finally:
        await engine.dispose()                             # закрити пул ДО смерті loop

@celery_app.task(name="app.modules.coins.tasks.sync_top_coins_task")
def sync_top_coins_task(limit: int = 100, convert: str = "USD") -> int:
    return asyncio.run(_run_sync(limit, convert))          # міст sync → async
```

**Чому задача — `def`, а не `async def`?**
Celery викликає задачу як звичайну функцію. `async def` повернув би **об'єкт корутини**, тіло **не виконалося б**, а Celery впав би на `EncodeError: Object of type coroutine is not JSON serializable`.

**Чому engine створюється всередині, а не імпортується з `database.py`?**
З'єднання asyncpg **прив'язані до loop**, у якому створені. `asyncio.run` на кожен запуск створює **новий** loop і потім його **закриває**. Глобальний engine тримав би в пулі з'єднання з **мертвого** loop → на другому запуску:
```
RuntimeError: ... attached to a different loop
RuntimeError: Event loop is closed
```

### FastAPI-ендпоінт

```python
@router.get("/coins")
async def list_coins(session: AsyncSession = Depends(get_async_session)):
    return await repo.list(session)   # loop належить uvicorn, просто await
```

Тут глобальний engine — **ок**, бо loop uvicorn живе весь час роботи сервера.

---

## 9. Типові помилки

| Помилка | Причина |
|---|---|
| `coroutine '...' was never awaited` | Викликав `async`-функцію без `await` |
| `'await' outside async function` | `await` у звичайній `def` |
| `asyncio.run() cannot be called from a running event loop` | `asyncio.run` всередині вже запущеного loop (наприклад, в `async def`-ендпоінті). Треба просто `await` |
| `attached to a different loop` / `Event loop is closed` | Ресурс (з'єднання, клієнт) створено в одному loop, використано в іншому |
| Сервер «зависає» під навантаженням | Блокуючий виклик (`time.sleep`, `requests`) в `async def` |
| `gather` не прискорив | Передав уже `await`-нуті результати, а не корутини |

---

## 10. Шпаргалка «коли що»

```
Задача чекає мережу/БД/диск (I/O-bound)?
├── так → async/await (asyncio)
│        └── немає async-бібліотеки → asyncio.to_thread(...)
└── ні, рахує (CPU-bound) → multiprocessing / ProcessPoolExecutor
```

| | Потоки (`threading`) | `asyncio` | Процеси (`multiprocessing`) |
|---|---|---|---|
| Для чого | I/O з sync-бібліотеками | I/O з async-бібліотеками | CPU-обчислення |
| Перемикання | ОС, будь-коли | Тільки на `await` | ОС |
| GIL заважає? | Для CPU — так | Для CPU — так | Ні |
| Вартість однієї «задачі» | ~МБ (стек потоку) | ~КБ (об'єкт корутини) | ~десятки МБ |

---

## ❓ Перевір себе

1. Що повертає виклик `async def f(): ...` → `f()`? Чому тіло не виконалось?
2. У чому різниця між `await a(); await b()` і `await asyncio.gather(a(), b())`?
3. Чому `time.sleep(1)` в `async def`-ендпоінті гальмує **всіх** користувачів, а `await asyncio.sleep(1)` — ні?
4. Чому `async def`-ендпоінт у FastAPI працює, а `async def`-задача в Celery — ні? Хто `await`-ить корутину в кожному випадку?
5. Що буде, якщо в `_run_sync` прибрати `await engine.dispose()`?
6. Що станеться, якщо викликати `asyncio.run(...)` всередині `async def`-ендпоінту?

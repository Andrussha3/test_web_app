# TestShop — учебный интернет-магазин для практики автоматизации тестирования

Готовое веб-приложение с фронтендом, бэкендом и базой данных. Создано специально для
практики в автотестировании: в нём есть типовые для реальных проектов сценарии
(авторизация, корзина, оформление заказа, админ-панель, REST API, CSRF-защита),
которые можно покрывать тестами на любом уровне.

## Стек технологий

| Слой          | Технологии |
|---------------|------------|
| Бэкенд        | Python 3.10+, Flask 3, Flask-SQLAlchemy, Werkzeug (хеширование паролей), CSRF-защита |
| База данных   | SQLite (файл `shop.db`, создаётся автоматически) + ORM SQLAlchemy |
| Фронтенд      | HTML5, CSS3, шаблонизатор Jinja2 (серверный рендеринг), минимальный vanilla JS |
| REST API      | JSON-эндпоинты каталога (для практики API-тестирования) |
| Автотесты     | pytest, Flask test client (функциональные), Selenium WebDriver (E2E, по желанию) |

## Функциональность приложения (что можно тестировать)

- **Каталог**: список товаров, пагинация, поиск по названию, фильтр по категориям.
- **Товар**: карточка товара, цена, остаток, добавление в корзину с проверкой остатка.
- **Корзина**: добавление/удаление/изменение количества, подсчёт суммы, учёт остатков.
- **Оформление заказа**: только для авторизованных, списание остатков, история заказов.
- **Авторизация**: регистрация (с валидацией полей), вход по логину или e-mail, выход.
- **Профиль**: просмотр данных и смена пароля.
- **Админ-панель** (роль `admin`): дашборд со статистикой, CRUD товаров, смена статусов
  заказов, список пользователей. Доступ ограничен (403 для обычных пользователей).
- **REST API** (только чтение): `/api/products`, `/api/products/<id>`, `/api/categories`.
- **CSRF-защита**: все POST-формы требуют токен (есть тест и для этого сценария).

## Требования

- Python 3.10+ (проверено на 3.14)
- Git (по желанию)

## Развертывание и запуск

Все команды выполняются в корневой папке проекта.

### 1. Создать виртуальное окружение

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Linux / macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Установить зависимости

```bash
pip install -r requirements.txt
```

### 3. Запустить приложение

```bash
python app.py
```

Приложение будет доступно по адресу: **http://localhost:8000**

При первом запуске автоматически создаются таблицы в SQLite и заполняются
демонстрационные данные (категории, товары, пользователи).

### 4. Демо-доступы

| Роль  | Логин  | Пароль     |
|-------|--------|------------|
| admin | `admin`| `admin123` |
| user  | `user` | `user123`  |

### 5. Автотесты

Автотесты сейчас в проекте **не хранятся** — их нужно реализовать поэтапно.
Пошаговый план от первого теста до CI/CD в Git описан в
**[`plan_test.md`](plan_test.md)**.

Полезные особенности приложения, которые стоит учесть при написании тестов:

- **CSRF**: у всех POST-форм есть скрытое поле `_csrf_token`. Для отключения защиты
  в тестах передайте в конфигурацию приложения `CSRF_ENABLED = False`.
- **Статусы заказов**: `new`, `processing`, `shipped`, `delivered`, `cancelled`.
- **Особенности поиска**: регистронезависим, реализован на стороне Python (SQLite
  `LIKE` не умеет корректно работать с кириллицей) — реальный «грабль», который
  полезно знать и проверять в тестах.
- **Пагинация**: 9 товаров на страницу, страница вне диапазона отдаёт пустой каталог (200).
- Неактивные товары не видны в каталоге и в API, но остаются в БД.
- Демо-данные создаются автоматически при первом запуске (см. `seed.py`).

## Структура проекта

```
aqa_test/
├── app.py                 # фабрика приложения, CSRF, обработчики ошибок
├── extensions.py          # экземпляр SQLAlchemy
├── models.py              # модели: User, Category, Product, Order, OrderItem
├── seed.py                # демо-данные (категории, товары, пользователи)
├── routes.py              # роуты: каталог, корзина, заказы, авторизация, профиль
├── routes_admin.py        # админ-панель (CRUD товаров, заказы, пользователи)
├── routes_api.py          # REST API (каталог)
├── requirements.txt
├── plan_test.md           # план поэтапной реализации автотестирования и CI/CD
├── static/
│   ├── css/style.css
│   └── js/main.js
└── templates/             # Jinja2-шаблоны
    ├── base.html
    ├── index.html, product.html, cart.html
    ├── login.html, register.html, profile.html
    ├── orders.html, order_detail.html, error.html
    └── admin/             # dashboard, products, product_form, orders, users
```

> Папка `tests/` будет создана на этапе 0–1 плана (`plan_test.md`).

## Примеры будущих тестов

**Функциональные тесты** (Flask test client) — быстрые, без браузера. Пример:

```python
def test_login_success(client):
    response = client.post('/login', data={
        'username': 'user',
        'password': 'user123',
    })
    assert response.status_code == 302
```

**E2E-тесты** (Selenium) — реальный браузер. Для них нужно запустить приложение
(`python app.py`) и установить драйвер:

```python
from selenium import webdriver
from selenium.webdriver.common.by import By

def test_ui_login():
    driver = webdriver.Chrome()
    try:
        driver.get('http://localhost:8000/login')
        driver.find_element(By.NAME, 'username').send_keys('user')
        driver.find_element(By.NAME, 'password').send_keys('user123')
        driver.find_element(By.TAG_NAME, 'form').submit()
        assert 'Мои заказы' in driver.page_source
    finally:
        driver.quit()
```

Драйвер для Chrome можно поставить автоматически:

```python
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()))
```

## Полезные команды (после реализации этапа 1 из `plan_test.md`)

```bash
pytest tests -v                     # запуск всех тестов
pytest tests/test_auth.py -v        # только тесты авторизации
pytest -k "cart" -v                 # тесты, в имени которых есть "cart"
pytest -q                           # краткий вывод
```

## Конфигурация (переменные окружения)

| Переменная | Назначение | По умолчанию |
|------------|-----------|--------------|
| `DATABASE_URL` | Путь к базе данных | `sqlite:///shop.db` |
| `SECRET_KEY` | Секретный ключ сессий | `dev-secret-key-change-me` |

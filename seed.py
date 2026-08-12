from extensions import db
from models import Category, Product, User

CATEGORIES = [
    ('Электроника', 'electronics'),
    ('Книги', 'books'),
    ('Одежда', 'clothes'),
    ('Дом и сад', 'home'),
]

PRODUCTS = [
    {
        'name': 'Смартфон Neo X 128 ГБ',
        'description': 'Смартфон с 6.5-дюймовым AMOLED-экраном, 128 ГБ памяти и камерой 50 Мп.',
        'price': '29990.00', 'stock': 25, 'category': 'electronics',
    },
    {
        'name': 'Наушники AirSound Pro',
        'description': 'Беспроводные наушники с шумоподавлением, время работы до 30 часов.',
        'price': '5990.00', 'stock': 40, 'category': 'electronics',
    },
    {
        'name': 'Ноутбук WorkBook 15',
        'description': 'Ноутбук с 15.6" экраном, 16 ГБ ОЗУ и SSD на 512 ГБ.',
        'price': '54990.00', 'stock': 12, 'category': 'electronics',
    },
    {
        'name': 'Чистый код',
        'description': 'Роберт Мартин. Создание, анализ и рефакторинг. Практические подходы.',
        'price': '1990.00', 'stock': 60, 'category': 'books',
    },
    {
        'name': 'Грокаем алгоритмы',
        'description': 'Адъюнкт Бхаргава. Иллюстрированное пособие для программистов.',
        'price': '1490.00', 'stock': 45, 'category': 'books',
    },
    {
        'name': 'Практика автоматизации тестирования',
        'description': 'Сборник кейсов по автоматизации тестирования веб-приложений.',
        'price': '2490.00', 'stock': 0, 'category': 'books',
    },
    {
        'name': 'Футболка "QA"',
        'description': 'Хлопковая футболка с надписью QA Engineer.',
        'price': '990.00', 'stock': 100, 'category': 'clothes',
    },
    {
        'name': 'Худи "DevOps"',
        'description': 'Тёплое худи с капюшоном и логотипом DevOps.',
        'price': '2990.00', 'stock': 30, 'category': 'clothes',
    },
    {
        'name': 'Кружка "CTRL+Z"',
        'description': 'Керамическая кружка 300 мл с надписью CTRL+Z.',
        'price': '590.00', 'stock': 80, 'category': 'home',
    },
    {
        'name': 'Лампа для стола',
        'description': 'LED-лампа с регулировкой яркости и температуры света.',
        'price': '1590.00', 'stock': 20, 'category': 'home',
    },
    {
        'name': 'Коврик для мыши',
        'description': 'Коврик с нескользящей основой, размер 80x30 см.',
        'price': '690.00', 'stock': 55, 'category': 'home',
    },
    {
        'name': 'Органайзер для проводов',
        'description': 'Набор для аккуратной укладки кабелей на рабочем столе.',
        'price': '890.00', 'stock': 15, 'category': 'home',
    },
]

INACTIVE_PRODUCTS = [
    {
        'name': 'Снятый с продажи товар',
        'description': 'Этот товар не должен отображаться в каталоге.',
        'price': '100.00', 'stock': 5, 'category': None, 'is_active': False,
    },
]


def seed_if_empty():
    if Category.query.count() == 0:
        for name, slug in CATEGORIES:
            db.session.add(Category(name=name, slug=slug))
        db.session.commit()

    if Product.query.count() == 0:
        cats = {c.slug: c for c in Category.query.all()}
        for data in PRODUCTS:
            _add_product(data, cats)
        for data in INACTIVE_PRODUCTS:
            _add_product(data, cats)
        db.session.commit()

    if User.query.count() == 0:
        admin = User(username='admin', email='admin@shop.test')
        admin.set_password('admin123')
        admin.role = 'admin'
        db.session.add(admin)

        user = User(username='user', email='user@shop.test')
        user.set_password('user123')
        db.session.add(user)
        db.session.commit()


def _add_product(data, cats):
    category = cats.get(data.get('category')) if data.get('category') else None
    db.session.add(Product(
        name=data['name'],
        description=data.get('description', ''),
        price=data['price'],
        stock=data.get('stock', 0),
        category_id=category.id if category else None,
        image_url=data.get('image_url'),
        is_active=data.get('is_active', True),
    ))

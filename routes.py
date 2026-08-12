import re
import math
from decimal import Decimal

from flask import abort, flash, redirect, render_template, request, session, url_for

from app import ORDER_STATUSES, get_current_user
from extensions import db
from models import Category, Order, OrderItem, Product, User
from routes_admin import register_admin_routes
from routes_api import register_api_routes

USERNAME_RE = re.compile(r'^[a-zA-Z0-9_.-]+$')
EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')


def register_routes(app):
    register_catalog_routes(app)
    register_cart_routes(app)
    register_order_routes(app)
    register_auth_routes(app)
    register_admin_routes(app)
    register_api_routes(app)


# --------------------------------------------------------------------------
# Catalog
# --------------------------------------------------------------------------

def register_catalog_routes(app):
    @app.get('/')
    def index():
        q = request.args.get('q', '').strip()
        category_slug = request.args.get('category', '')
        page = request.args.get('page', 1, type=int)
        per_page = 9

        query = Product.query.filter_by(is_active=True)
        if category_slug:
            query = query.join(Category).filter(Category.slug == category_slug)

        products = list(query.all())
        if q:
            lowered = q.casefold()
            products = [p for p in products if lowered in p.name.casefold()]
        products.sort(key=lambda p: (p.created_at, p.id), reverse=True)

        total = len(products)
        pages = max(1, math.ceil(total / per_page))
        start = (page - 1) * per_page
        page_items = products[start:start + per_page]

        categories = Category.query.order_by(Category.name).all()

        return render_template(
            'index.html',
            products=page_items,
            categories=categories,
            q=q,
            category_slug=category_slug,
            total=total,
            pages=pages,
            page=page,
            has_prev=page > 1,
            has_next=page < pages,
            prev_page=page - 1 if page > 1 else None,
            next_page=page + 1 if page < pages else None,
        )

    @app.get('/product/<int:product_id>')
    def product_detail(product_id):
        product = db.session.get(Product, product_id)
        if product is None or not product.is_active:
            abort(404)
        return render_template('product.html', product=product)


# --------------------------------------------------------------------------
# Cart
# --------------------------------------------------------------------------

def cart_details():
    items = []
    total = Decimal('0')
    for entry in session.get('cart', []):
        product = db.session.get(Product, entry.get('product_id'))
        if product is None or not product.is_active:
            continue
        qty = int(entry.get('qty', 0))
        if qty < 1:
            continue
        line_total = Decimal(product.price) * qty
        total += line_total
        items.append({'product': product, 'qty': qty, 'line_total': line_total})
    return items, total


def register_cart_routes(app):
    @app.post('/product/<int:product_id>/add-to-cart')
    def add_to_cart(product_id):
        product = db.session.get(Product, product_id)
        if product is None or not product.is_active:
            abort(404)

        try:
            qty = int(request.form.get('quantity', '1'))
        except (ValueError, TypeError):
            qty = 0
        if qty < 1:
            flash('Некорректное количество.', 'error')
            return redirect(request.referrer or url_for('index'))
        if product.stock < qty:
            flash(
                f'Недостаточно товара на складе (доступно: {product.stock} шт.).',
                'error',
            )
            return redirect(request.referrer or url_for('index'))

        cart = session.get('cart', [])
        for entry in cart:
            if entry['product_id'] == product_id:
                if entry['qty'] + qty > product.stock:
                    flash(
                        f'Недостаточно товара на складе (доступно: {product.stock} шт.).',
                        'error',
                    )
                    return redirect(request.referrer or url_for('index'))
                entry['qty'] += qty
                break
        else:
            cart.append({'product_id': product_id, 'qty': qty})
        session['cart'] = cart

        flash(f'Товар «{product.name}» добавлен в корзину.', 'success')
        return redirect(request.referrer or url_for('index'))

    @app.get('/cart')
    def view_cart():
        items, total = cart_details()
        return render_template('cart.html', items=items, total=total)

    @app.post('/cart/update')
    def update_cart():
        try:
            product_id = int(request.form.get('product_id', '0'))
            qty = int(request.form.get('quantity', '0'))
        except (ValueError, TypeError):
            flash('Некорректные данные.', 'error')
            return redirect(url_for('view_cart'))

        product = db.session.get(Product, product_id)
        cart = session.get('cart', [])

        for entry in cart:
            if entry['product_id'] == product_id:
                if qty < 1:
                    cart.remove(entry)
                    flash('Товар удалён из корзины.', 'success')
                elif product is not None and qty > product.stock:
                    flash(
                        f'Доступно только {product.stock} шт. товара «{product.name}».',
                        'error',
                    )
                else:
                    entry['qty'] = qty
                    flash('Количество обновлено.', 'success')
                break

        session['cart'] = cart
        return redirect(url_for('view_cart'))

    @app.post('/cart/remove')
    def remove_from_cart():
        try:
            product_id = int(request.form.get('product_id', '0'))
        except (ValueError, TypeError):
            product_id = 0
        cart = [e for e in session.get('cart', []) if e['product_id'] != product_id]
        session['cart'] = cart
        flash('Товар удалён из корзины.', 'success')
        return redirect(url_for('view_cart'))


# --------------------------------------------------------------------------
# Orders
# --------------------------------------------------------------------------

def register_order_routes(app):
    @app.post('/checkout')
    def checkout():
        user = get_current_user()
        if user is None:
            flash('Войдите, чтобы оформить заказ.', 'error')
            return redirect(url_for('login'))

        items, total = cart_details()
        if not items:
            flash('Корзина пуста.', 'error')
            return redirect(url_for('view_cart'))

        for entry in items:
            if entry['product'].stock < entry['qty']:
                flash(
                    f'Недостаточно товара «{entry["product"].name}» на складе.',
                    'error',
                )
                return redirect(url_for('view_cart'))

        order = Order(user_id=user.id, status='new', total=total)
        for entry in items:
            product = entry['product']
            order.items.append(OrderItem(
                product_id=product.id,
                name=product.name,
                price=product.price,
                quantity=entry['qty'],
            ))
            product.stock -= entry['qty']
        db.session.add(order)
        db.session.commit()

        session['cart'] = []
        flash(f'Заказ #{order.id} успешно оформлен.', 'success')
        return redirect(url_for('order_detail', order_id=order.id))

    @app.get('/orders')
    def orders():
        user = get_current_user()
        if user is None:
            return redirect(url_for('login'))
        user_orders = Order.query.filter_by(user_id=user.id).order_by(
            Order.created_at.desc()).all()
        return render_template('orders.html', orders=user_orders)

    @app.get('/order/<int:order_id>')
    def order_detail(order_id):
        user = get_current_user()
        order = db.session.get(Order, order_id)
        if order is None:
            abort(404)
        if user is None or (order.user_id != user.id and not user.is_admin):
            abort(403)
        return render_template('order_detail.html', order=order, statuses=ORDER_STATUSES)


# --------------------------------------------------------------------------
# Auth
# --------------------------------------------------------------------------

def register_auth_routes(app):
    @app.route('/register', methods=['GET', 'POST'])
    def register():
        if request.method == 'POST':
            username = request.form.get('username', '').strip()
            email = request.form.get('email', '').strip().lower()
            password = request.form.get('password', '')
            password_confirm = request.form.get('password_confirm', '')

            error = None
            if len(username) < 3:
                error = 'Имя пользователя должно быть не короче 3 символов.'
            elif not USERNAME_RE.match(username):
                error = ('Имя пользователя может содержать только буквы, цифры, '
                         'точку, дефис и подчёркивание.')
            elif not EMAIL_RE.match(email):
                error = 'Некорректный e-mail.'
            elif len(password) < 8:
                error = 'Пароль должен быть не короче 8 символов.'
            elif password != password_confirm:
                error = 'Пароли не совпадают.'
            elif User.query.filter_by(username=username).first():
                error = 'Пользователь с таким именем уже существует.'
            elif User.query.filter_by(email=email).first():
                error = 'Пользователь с таким e-mail уже существует.'

            if error:
                flash(error, 'error')
                return render_template(
                    'register.html', username=username, email=email), 400

            user = User(username=username, email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()

            session['user_id'] = user.id
            flash('Регистрация прошла успешно!', 'success')
            return redirect(url_for('index'))

        return render_template('register.html')

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if request.method == 'POST':
            login_input = request.form.get('username', '').strip()
            password = request.form.get('password', '')
            user = User.query.filter(
                (User.username == login_input) | (User.email == login_input)).first()
            if user is None or not user.check_password(password):
                flash('Неверное имя пользователя или пароль.', 'error')
                return render_template('login.html', username=login_input), 401
            session['user_id'] = user.id
            flash(f'Добро пожаловать, {user.username}!', 'success')
            return redirect(url_for('index'))

        return render_template('login.html')

    @app.post('/logout')
    def logout():
        session.clear()
        flash('Вы вышли из системы.', 'success')
        return redirect(url_for('index'))

    @app.route('/profile', methods=['GET', 'POST'])
    def profile():
        user = get_current_user()
        if user is None:
            return redirect(url_for('login'))

        if request.method == 'POST':
            current_password = request.form.get('current_password', '')
            new_password = request.form.get('new_password', '')
            confirm = request.form.get('confirm', '')

            if not user.check_password(current_password):
                flash('Текущий пароль указан неверно.', 'error')
            elif len(new_password) < 8:
                flash('Новый пароль должен быть не короче 8 символов.', 'error')
            elif new_password != confirm:
                flash('Пароли не совпадают.', 'error')
            else:
                user.set_password(new_password)
                db.session.commit()
                flash('Пароль изменён.', 'success')
            return redirect(url_for('profile'))

        return render_template('profile.html', user=user)

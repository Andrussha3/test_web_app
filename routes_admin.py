import functools
from decimal import Decimal

from flask import abort, flash, redirect, render_template, request, url_for

from app import ORDER_STATUSES, get_current_user
from extensions import db
from models import Category, Order, Product, User
from sqlalchemy import func


def validate_product_form(data):
    name = data.get('name', '').strip()
    if len(name) < 3:
        return 'Название товара должно быть не короче 3 символов.'
    try:
        price = Decimal(data.get('price', ''))
        if price <= 0:
            return 'Цена должна быть больше нуля.'
    except (ValueError, TypeError, ArithmeticError):
        return 'Некорректная цена.'
    try:
        stock = int(data.get('stock', ''))
        if stock < 0:
            return 'Количество на складе не может быть отрицательным.'
    except (ValueError, TypeError):
        return 'Некорректное количество на складе.'
    return None


def register_admin_routes(app):
    def admin_required(view):
        @functools.wraps(view)
        def wrapped(*args, **kwargs):
            user = get_current_user()
            if user is None:
                flash('Требуется вход в систему.', 'error')
                return redirect(url_for('login'))
            if not user.is_admin:
                abort(403)
            return view(*args, **kwargs)
        return wrapped

    @app.get('/admin')
    @admin_required
    def admin_dashboard():
        stats = {
            'products': Product.query.count(),
            'orders': Order.query.count(),
            'users': User.query.count(),
            'revenue': db.session.query(func.sum(Order.total))
                .filter(Order.status != 'cancelled').scalar() or 0,
        }
        recent_orders = Order.query.order_by(Order.created_at.desc()).limit(5).all()
        return render_template(
            'admin/dashboard.html', stats=stats, recent_orders=recent_orders)

    @app.get('/admin/products')
    @admin_required
    def admin_products():
        products = Product.query.order_by(Product.created_at.desc()).all()
        return render_template('admin/products.html', products=products)

    @app.route('/admin/products/new', methods=['GET', 'POST'])
    @admin_required
    def admin_product_new():
        categories = Category.query.order_by(Category.name).all()
        if request.method == 'POST':
            error = validate_product_form(request.form)
            if error:
                flash(error, 'error')
                return render_template(
                    'admin/product_form.html', categories=categories, product=None), 400

            product = Product(
                name=request.form['name'].strip(),
                description=request.form.get('description', ''),
                price=Decimal(request.form['price']),
                stock=int(request.form['stock']),
                category_id=int(request.form['category_id'])
                    if request.form.get('category_id') else None,
                image_url=request.form.get('image_url', '').strip() or None,
                is_active=bool(request.form.get('is_active')),
            )
            db.session.add(product)
            db.session.commit()
            flash(f'Товар «{product.name}» создан.', 'success')
            return redirect(url_for('admin_products'))

        return render_template(
            'admin/product_form.html', categories=categories, product=None)

    @app.route('/admin/products/<int:product_id>/edit', methods=['GET', 'POST'])
    @admin_required
    def admin_product_edit(product_id):
        product = db.session.get(Product, product_id)
        if product is None:
            abort(404)
        categories = Category.query.order_by(Category.name).all()

        if request.method == 'POST':
            error = validate_product_form(request.form)
            if error:
                flash(error, 'error')
                return render_template(
                    'admin/product_form.html',
                    categories=categories, product=product), 400

            product.name = request.form['name'].strip()
            product.description = request.form.get('description', '')
            product.price = Decimal(request.form['price'])
            product.stock = int(request.form['stock'])
            product.category_id = int(request.form['category_id']) \
                if request.form.get('category_id') else None
            product.image_url = request.form.get('image_url', '').strip() or None
            product.is_active = bool(request.form.get('is_active'))
            db.session.commit()
            flash('Товар обновлён.', 'success')
            return redirect(url_for('admin_products'))

        return render_template(
            'admin/product_form.html', categories=categories, product=product)

    @app.post('/admin/products/<int:product_id>/delete')
    @admin_required
    def admin_product_delete(product_id):
        product = db.session.get(Product, product_id)
        if product is None:
            abort(404)
        name = product.name
        db.session.delete(product)
        db.session.commit()
        flash(f'Товар «{name}» удалён.', 'success')
        return redirect(url_for('admin_products'))

    @app.get('/admin/orders')
    @admin_required
    def admin_orders():
        orders_list = Order.query.order_by(Order.created_at.desc()).all()
        return render_template(
            'admin/orders.html', orders=orders_list, statuses=ORDER_STATUSES)

    @app.post('/admin/orders/<int:order_id>/status')
    @admin_required
    def admin_order_status(order_id):
        order = db.session.get(Order, order_id)
        if order is None:
            abort(404)
        new_status = request.form.get('status', '')
        if new_status not in ORDER_STATUSES:
            flash('Некорректный статус.', 'error')
        elif order.status == new_status:
            flash('Статус не изменился.', 'error')
        else:
            order.status = new_status
            db.session.commit()
            flash(
                f'Статус заказа #{order.id} изменён на «{new_status}».', 'success')
        return redirect(url_for('admin_orders'))

    @app.get('/admin/users')
    @admin_required
    def admin_users():
        users = User.query.order_by(User.created_at.desc()).all()
        return render_template('admin/users.html', users=users)

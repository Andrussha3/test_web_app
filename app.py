import os
import secrets
from decimal import Decimal

from flask import Flask, abort, g, jsonify, render_template, request, session

from extensions import db
from models import User

ORDER_STATUSES = {
    'new': ['processing', 'cancelled'],
    'processing': ['shipped', 'cancelled'],
    'shipped': ['delivered', 'cancelled'],
    'delivered': [],
    'cancelled': [],
}


def register_routes(app):
    from routes import register_routes as _register
    _register(app)
from seed import seed_if_empty

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def create_app(config=None):
    app = Flask(__name__)
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-me')
    app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get(
        'DATABASE_URL', 'sqlite:///' + os.path.join(BASE_DIR, 'shop.db'))
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['CSRF_ENABLED'] = True
    if config:
        app.config.update(config)

    db.init_app(app)

    app.jinja_env.filters['money'] = format_money
    app.jinja_env.globals['csrf_token'] = csrf_token
    app.jinja_env.globals['order_statuses'] = ORDER_STATUSES

    @app.context_processor
    def inject_globals():
        return {
            'current_user': get_current_user(),
            'cart_count': cart_count(),
        }

    @app.before_request
    def csrf_protect():
        if request.method in ('POST', 'PUT', 'PATCH', 'DELETE'):
            if app.config.get('CSRF_ENABLED') and not request.path.startswith('/api/'):
                token = session.get('_csrf_token', '')
                form_token = request.form.get('_csrf_token', '')
                if not token or not secrets.compare_digest(token, form_token):
                    abort(400, description='CSRF token mismatch')

    register_error_handlers(app)
    register_routes(app)

    with app.app_context():
        db.create_all()
        seed_if_empty()

    return app


def register_error_handlers(app):
    @app.errorhandler(400)
    def bad_request(e):
        if request.path.startswith('/api/'):
            return jsonify({'error': 'Bad Request', 'message': getattr(e, 'description', '')}), 400
        return render_template('error.html', code=400,
                               message=getattr(e, 'description', 'Bad Request')), 400

    @app.errorhandler(403)
    def forbidden(e):
        if request.path.startswith('/api/'):
            return jsonify({'error': 'Forbidden'}), 403
        return render_template('error.html', code=403, message='Доступ запрещён.'), 403

    @app.errorhandler(404)
    def not_found(e):
        if request.path.startswith('/api/'):
            return jsonify({'error': 'Not Found'}), 404
        return render_template('error.html', code=404, message='Страница не найдена.'), 404

    @app.errorhandler(405)
    def method_not_allowed(e):
        if request.path.startswith('/api/'):
            return jsonify({'error': 'Method Not Allowed'}), 405
        return render_template('error.html', code=405, message='Метод не разрешён.'), 405


def format_money(value):
    try:
        return '{:,.2f}'.format(Decimal(value))
    except (ValueError, TypeError, ArithmeticError):
        return value


def csrf_token():
    if '_csrf_token' not in session:
        session['_csrf_token'] = secrets.token_hex(32)
    return session['_csrf_token']


def get_current_user():
    user_id = session.get('user_id')
    if user_id is None:
        return None
    user = getattr(g, 'user', None)
    if user is None:
        user = db.session.get(User, user_id)
        g.user = user
    return user


def cart_items():
    return session.get('cart', [])


def cart_count():
    return sum(item.get('qty', 0) for item in cart_items())


if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=8000, debug=True)

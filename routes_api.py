from flask import abort, jsonify, request

from extensions import db
from models import Category, Product


def product_to_dict(product):
    return {
        'id': product.id,
        'name': product.name,
        'description': product.description,
        'price': float(product.price),
        'stock': product.stock,
        'is_active': product.is_active,
        'image_url': product.image_url,
        'category': product.category.name if product.category else None,
        'created_at': product.created_at.isoformat() if product.created_at else None,
    }


def register_api_routes(app):
    @app.get('/api/products')
    def api_products():
        q = request.args.get('q', '').strip()
        category = request.args.get('category', '')
        query = Product.query.filter_by(is_active=True)
        if category:
            query = query.join(Category).filter(Category.slug == category)
        products = list(query.order_by(Product.id).all())
        if q:
            lowered = q.casefold()
            products = [p for p in products if lowered in p.name.casefold()]
        return jsonify({
            'count': len(products),
            'products': [product_to_dict(p) for p in products],
        })

    @app.get('/api/products/<int:product_id>')
    def api_product_detail(product_id):
        product = db.session.get(Product, product_id)
        if product is None or not product.is_active:
            abort(404)
        return jsonify(product_to_dict(product))

    @app.get('/api/categories')
    def api_categories():
        categories = Category.query.order_by(Category.name).all()
        return jsonify({
            'count': len(categories),
            'categories': [
                {'id': c.id, 'name': c.name, 'slug': c.slug}
                for c in categories
            ],
        })

from flask import Blueprint, render_template, request, jsonify, session, flash, redirect, url_for
from models import db, Product, StockMovement, User
from datetime import datetime

product_bp = Blueprint('product', __name__, url_prefix='/products')

@product_bp.route('/')
def products_list():
    """Display products page"""
    if 'user_id' not in session:
        flash('Please login first', 'warning')
        return redirect(url_for('login'))
    
    user = User.query.get(session['user_id'])
    products = Product.query.all()
    return render_template('products.html', products=products, user=user)

@product_bp.route('/add', methods=['GET', 'POST'])
def add_product():
    """Add new product"""
    if 'user_id' not in session:
        flash('Please login first', 'warning')
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        quantity = int(request.form.get('quantity', 0))
        low_threshold = int(request.form.get('low_threshold', 10))
        price = float(request.form.get('price', 0))
        barcode = request.form.get('barcode')
        
        product = Product(
            name=name,
            description=description,
            quantity=quantity,
            low_threshold=low_threshold,
            price=price,
            barcode=barcode
        )
        
        db.session.add(product)
        db.session.commit()
        
        # Log initial stock movement if quantity > 0
        if quantity > 0:
            movement = StockMovement(
                product_id=product.id,
                quantity_change=quantity,
                movement_type='restock',
                user_id=session['user_id'],
                notes='Initial stock'
            )
            db.session.add(movement)
            db.session.commit()
        
        flash('Product added successfully!', 'success')
        return redirect(url_for('product.products_list'))
    
    return render_template('add_product.html')

@product_bp.route('/edit/<int:product_id>', methods=['GET', 'POST'])
def edit_product(product_id):
    """Edit existing product"""
    if 'user_id' not in session:
        flash('Please login first', 'warning')
        return redirect(url_for('login'))
    
    product = Product.query.get_or_404(product_id)
    
    if request.method == 'POST':
        product.name = request.form.get('name')
        product.description = request.form.get('description')
        product.quantity = int(request.form.get('quantity', product.quantity))
        product.low_threshold = int(request.form.get('low_threshold', 10))
        product.price = float(request.form.get('price', 0))
        product.barcode = request.form.get('barcode')
        product.updated_at = datetime.utcnow()
        
        db.session.commit()
        flash('Product updated successfully!', 'success')
        return redirect(url_for('product.products_list'))
    
    return render_template('edit_product.html', product=product)

@product_bp.route('/delete/<int:product_id>')
def delete_product(product_id):
    """Delete a product"""
    if 'user_id' not in session:
        flash('Please login first', 'warning')
        return redirect(url_for('login'))
    
    product = Product.query.get_or_404(product_id)
    db.session.delete(product)
    db.session.commit()
    flash('Product deleted successfully!', 'success')
    return redirect(url_for('product.products_list'))

@product_bp.route('/restock/<int:product_id>', methods=['POST'])
def restock_product(product_id):
    """API endpoint to restock product"""
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    product = Product.query.get_or_404(product_id)
    data = request.get_json()
    quantity = data.get('quantity', 0)
    
    if quantity <= 0:
        return jsonify({'error': 'Quantity must be positive'}), 400
    
    product.quantity += quantity
    product.updated_at = datetime.utcnow()
    db.session.commit()
    
    movement = StockMovement(
        product_id=product_id,
        quantity_change=quantity,
        movement_type='restock',
        user_id=session['user_id'],
        notes=f'Restocked {quantity} units'
    )
    db.session.add(movement)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': f'Restocked {quantity} units',
        'new_quantity': product.quantity,
        'timestamp': datetime.utcnow().isoformat()
    })

@product_bp.route('/api/products')
def api_products():
    """API endpoint to get all products"""
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    products = Product.query.all()
    return jsonify([{
        'id': p.id,
        'name': p.name,
        'description': p.description,
        'quantity': p.quantity,
        'low_threshold': p.low_threshold,
        'price': p.price,
        'barcode': p.barcode,
        'created_at': p.created_at.isoformat() if p.created_at else None,
        'updated_at': p.updated_at.isoformat() if p.updated_at else None
    } for p in products])
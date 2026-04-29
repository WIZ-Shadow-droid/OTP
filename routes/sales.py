from flask import Blueprint, render_template, request, jsonify, session, flash, redirect, url_for
from models import db, Product, Sale, StockMovement, User
from datetime import datetime, date

sales_bp = Blueprint('sales', __name__, url_prefix='/sales')

@sales_bp.route('/')
def sales_page():
    """Display sales page"""
    if 'user_id' not in session:
        flash('Please login first', 'warning')
        return redirect(url_for('login'))
    
    user = User.query.get(session['user_id'])
    products = Product.query.all()
    recent_sales = Sale.query.order_by(Sale.sale_date.desc()).limit(50).all()
    
    return render_template('sales.html', 
                         user=user, 
                         products=products, 
                         recent_sales=recent_sales)

@sales_bp.route('/api/create', methods=['POST'])
def create_sale():
    """API endpoint to create a sale"""
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = request.get_json()
    product = Product.query.get_or_404(data['product_id'])
    quantity = data.get('quantity', 1)
    customer_name = data.get('customer_name', 'Walk-in Customer')
    
    if product.quantity < quantity:
        return jsonify({'error': 'Insufficient stock'}), 400
    
    # Create sale record
    sale = Sale(
        invoice_number=f"INV-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{product.id}",
        product_id=product.id,
        quantity=quantity,
        unit_price=product.price,
        total_price=product.price * quantity,
        user_id=session['user_id'],
        customer_name=customer_name
    )
    
    # Update product quantity
    product.quantity -= quantity
    product.updated_at = datetime.utcnow()
    
    db.session.add(sale)
    db.session.commit()
    
    # Log stock movement
    movement = StockMovement(
        product_id=product.id,
        quantity_change=-quantity,
        movement_type='sale',
        user_id=session['user_id'],
        notes=f"Sale to {customer_name}"
    )
    db.session.add(movement)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Sale recorded successfully',
        'invoice_number': sale.invoice_number,
        'remaining_stock': product.quantity,
        'total_amount': sale.total_price
    })

@sales_bp.route('/api/sales')
def get_sales():
    """API endpoint to get recent sales"""
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    sales = Sale.query.order_by(Sale.sale_date.desc()).limit(100).all()
    return jsonify([{
        'id': s.id,
        'invoice_number': s.invoice_number,
        'product_name': s.product.name,
        'quantity': s.quantity,
        'unit_price': s.unit_price,
        'total_price': s.total_price,
        'sale_date': s.sale_date.isoformat(),
        'customer_name': s.customer_name
    } for s in sales])

@sales_bp.route('/api/today-stats')
def today_stats():
    """API endpoint for today's sales statistics"""
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    today = date.today()
    today_sales = Sale.query.filter(db.func.date(Sale.sale_date) == today).all()
    
    total_sales = sum(s.total_price for s in today_sales)
    total_items = sum(s.quantity for s in today_sales)
    
    return jsonify({
        'total_sales': float(total_sales),
        'total_items': total_items,
        'transaction_count': len(today_sales)
    })
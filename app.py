from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from models import db, User, Product, StockTransaction, StockAlert, Sale
from datetime import datetime
from functools import wraps
import uuid

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///stock_management.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

# ==================== DECORATORS FOR ROLE-BASED ACCESS ====================

def login_required(f):
    """Require user to be logged in"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login first', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """Require admin role"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login first', 'warning')
            return redirect(url_for('login'))
        user = User.query.get(session['user_id'])
        if user.role != 'admin':
            flash('Access denied. Admin privileges required.', 'error')
            return redirect(url_for('stockman_dashboard'))
        return f(*args, **kwargs)
    return decorated_function

def stockman_required(f):
    """Require stock manager role (staff)"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login first', 'warning')
            return redirect(url_for('login'))
        user = User.query.get(session['user_id'])
        if user.role not in ['staff', 'admin']:
            flash('Access denied. Stock manager privileges required.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# ==================== HELPER FUNCTIONS ====================

def check_stock_alert(product):
    """Create alert if stock is low"""
    if product.quantity <= 0:
        existing = StockAlert.query.filter_by(
            product_id=product.id, 
            alert_type='OUT_OF_STOCK', 
            is_resolved=False
        ).first()
        if not existing:
            alert = StockAlert(
                product_id=product.id,
                alert_type='OUT_OF_STOCK',
                message=f'{product.name} is OUT OF STOCK!'
            )
            db.session.add(alert)
    elif product.quantity <= product.low_threshold:
        existing = StockAlert.query.filter_by(
            product_id=product.id,
            alert_type='LOW_STOCK',
            is_resolved=False
        ).first()
        if not existing:
            alert = StockAlert(
                product_id=product.id,
                alert_type='LOW_STOCK',
                message=f'{product.name} is low on stock! Only {product.quantity} units left.'
            )
            db.session.add(alert)
    else:
        alerts = StockAlert.query.filter_by(
            product_id=product.id,
            is_resolved=False
        ).all()
        for alert in alerts:
            alert.is_resolved = True
            alert.resolved_at = datetime.utcnow()

def create_transaction(product_id, transaction_type, quantity, reason, user_id):
    """Create stock transaction record"""
    product = Product.query.get(product_id)
    if not product:
        return None
    
    transaction = StockTransaction(
        product_id=product_id,
        transaction_type=transaction_type,
        quantity=quantity,
        previous_quantity=product.quantity - quantity if transaction_type == 'IN' else product.quantity + quantity,
        new_quantity=product.quantity,
        reason=reason,
        user_id=user_id,
        reference_number=f"{transaction_type}-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6]}"
    )
    db.session.add(transaction)
    return transaction

# ==================== DATABASE INITIALIZATION ====================

with app.app_context():
    db.create_all()
    
    # Create admin user
    if not User.query.filter_by(username='admin').first():
        admin = User(username='admin', email='admin@stockflow.com', role='admin')
        admin.set_password('admin123')
        db.session.add(admin)
        print("✓ Admin user created")
    
    # Create stock manager (staff)
    if not User.query.filter_by(username='stockman').first():
        stockman = User(username='stockman', email='stockman@stockflow.com', role='staff')
        stockman.set_password('stockman123')
        db.session.add(stockman)
        print("✓ Stock Manager user created")
    
    # Create sample products
    if Product.query.count() == 0:
        products = [
            Product(name='Wireless Mouse', description='Ergonomic wireless mouse', quantity=24, low_threshold=10, price=29.99),
            Product(name='Mechanical Keyboard', description='RGB mechanical keyboard', quantity=8, low_threshold=5, price=89.99),
            Product(name='USB-C Cable', description='Fast charging cable', quantity=42, low_threshold=15, price=12.99),
            Product(name='Monitor 24 inch', description='Full HD monitor', quantity=5, low_threshold=3, price=199.99),
            Product(name='Laptop Stand', description='Adjustable laptop stand', quantity=12, low_threshold=6, price=45.99),
        ]
        for product in products:
            db.session.add(product)
        db.session.commit()
        print("✓ Sample products created")
    
    db.session.commit()

# ==================== AUTHENTICATION ROUTES ====================

@app.route('/')
def index():
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
        if user and user.role == 'admin':
            return redirect(url_for('admin_dashboard'))
        return redirect(url_for('stockman_dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role
            session['login_time'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            flash(f'Welcome back, {user.username}!', 'success')
            
            if user.role == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('stockman_dashboard'))
        else:
            flash('Invalid username or password', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out', 'info')
    return redirect(url_for('login'))

# ==================== STOCK MANAGER DASHBOARD ====================

@app.route('/stockman/dashboard')
@stockman_required
def stockman_dashboard():
    user = User.query.get(session['user_id'])
    products = Product.query.all()
    total_products = Product.query.count()
    total_stock = db.session.query(db.func.sum(Product.quantity)).scalar() or 0
    low_stock_count = Product.query.filter(Product.quantity <= Product.low_threshold).count()
    alerts = StockAlert.query.filter_by(is_resolved=False).all()
    
    return render_template('stockman_dashboard.html', 
                         user=user,
                         products=products,
                         total_products=total_products,
                         total_stock=total_stock,
                         low_stock_count=low_stock_count,
                         alerts=alerts,
                         datetime=datetime)

@app.route('/stockman/stock/in', methods=['GET', 'POST'])
@stockman_required
def stockman_stock_in():
    if request.method == 'POST':
        product_id = request.form.get('product_id')
        quantity = int(request.form.get('quantity'))
        reason = request.form.get('reason', 'Stock addition')
        
        product = Product.query.get(product_id)
        if product:
            old_quantity = product.quantity
            product.quantity += quantity
            product.updated_at = datetime.utcnow()
            
            create_transaction(product_id, 'IN', quantity, reason, session['user_id'])
            check_stock_alert(product)
            
            db.session.commit()
            flash(f'✅ Added {quantity} units of {product.name} to stock!', 'success')
            flash(f'📊 Stock changed from {old_quantity} to {product.quantity} units', 'info')
        else:
            flash('Product not found!', 'error')
        
        return redirect(url_for('stockman_stock_in'))
    
    products = Product.query.all()
    return render_template('stockman_stock_in.html', products=products, datetime=datetime)

@app.route('/stockman/stock/out', methods=['GET', 'POST'])
@stockman_required
def stockman_stock_out():
    if request.method == 'POST':
        product_id = request.form.get('product_id')
        quantity = int(request.form.get('quantity'))
        reason = request.form.get('reason', 'Stock removal')
        
        product = Product.query.get(product_id)
        if product:
            if product.quantity >= quantity:
                old_quantity = product.quantity
                product.quantity -= quantity
                product.updated_at = datetime.utcnow()
                
                create_transaction(product_id, 'OUT', quantity, reason, session['user_id'])
                check_stock_alert(product)
                
                db.session.commit()
                flash(f'✅ Removed {quantity} units of {product.name} from stock!', 'success')
                flash(f'📊 Stock changed from {old_quantity} to {product.quantity} units', 'info')
            else:
                flash(f'❌ Insufficient stock! Only {product.quantity} units available.', 'error')
        else:
            flash('Product not found!', 'error')
        
        return redirect(url_for('stockman_stock_out'))
    
    products = Product.query.all()
    return render_template('stockman_stock_out.html', products=products, datetime=datetime)

@app.route('/stockman/transactions')
@stockman_required
def stockman_transactions():
    transactions = StockTransaction.query.order_by(StockTransaction.timestamp.desc()).limit(100).all()
    return render_template('stockman_transaction.html', transactions=transactions, datetime=datetime)

@app.route('/stockman/alerts')
@stockman_required
def stockman_alerts():
    alerts = StockAlert.query.filter_by(is_resolved=False).order_by(StockAlert.created_at.desc()).all()
    resolved_alerts = StockAlert.query.filter_by(is_resolved=True).order_by(StockAlert.resolved_at.desc()).limit(50).all()
    return render_template('stockman_alerts.html', alerts=alerts, resolved_alerts=resolved_alerts, datetime=datetime)

@app.route('/stockman/alert/resolve/<int:alert_id>')
@stockman_required
def stockman_resolve_alert(alert_id):
    alert = StockAlert.query.get_or_404(alert_id)
    alert.is_resolved = True
    alert.resolved_at = datetime.utcnow()
    db.session.commit()
    flash('Alert resolved!', 'success')
    return redirect(url_for('stockman_alerts'))

# ==================== ADMIN DASHBOARD ====================

@app.route('/admin_dashboard')
@admin_required
def admin_dashboard():
    user = User.query.get(session.get('user_id'))
    products = Product.query.all()

    total_users = User.query.count()
    total_products = len(products)
    total_stock = sum(p.quantity for p in products)
    total_transactions = 0
    low_stock_count = len([p for p in products if p.quantity < 5])

    return render_template(
        'admin_dashboard.html',
        items=products,
        user=user,
        products=products,
        total_users=total_users,
        total_products=total_products,
        total_stock=total_stock,
        total_transactions=total_transactions,
        low_stock_count=low_stock_count,
        datetime=datetime,
        session=session
    )

@app.route('/products')
@login_required
def products_page():
    products = Product.query.all()
    return render_template('products.html', products=products, datetime=datetime)

@app.route('/add', methods=['GET', 'POST'])
@admin_required
def add_product_page():
    if request.method == 'POST':
        product = Product(
            name=request.form.get('name'),
            description=request.form.get('description'),
            quantity=int(request.form.get('quantity', 0)),
            low_threshold=int(request.form.get('low_threshold', 10)),
            price=float(request.form.get('price', 0)),
            barcode=request.form.get('barcode')
        )
        db.session.add(product)
        db.session.commit()
        flash('Product added successfully!', 'success')
        return redirect(url_for('products_page'))

    return render_template('admin_add_product.html', datetime=datetime)

@app.route('/admin/products')
@admin_required
def admin_products():
    products = Product.query.all()
    return render_template('products.html', products=products, datetime=datetime)

@app.route('/admin/product/delete/<int:product_id>')
@admin_required
def admin_delete_product(product_id):
    product = Product.query.get_or_404(product_id)
    
    # 1. Find and delete all transactions for this product first
    StockTransaction.query.filter_by(product_id=product_id).delete()
    
    db.session.delete(product)
    db.session.commit()
    
    return redirect(url_for('admin_products'))

@app.route('/admin/product/add', methods=['GET', 'POST'])
@admin_required
def admin_add_product():
    if request.method == 'POST':
        product = Product(
            name=request.form.get('name'),
            description=request.form.get('description'),
            quantity=int(request.form.get('quantity', 0)),
            low_threshold=int(request.form.get('low_threshold', 10)),
            price=float(request.form.get('price', 0)),
            barcode=request.form.get('barcode')
        )
        db.session.add(product)
        db.session.commit()
        flash('Product added successfully!', 'success')
        return redirect(url_for('admin_products'))
    
    return render_template('admin_add_product.html', datetime=datetime)

@app.route('/admin/product/edit/<int:product_id>', methods=['GET', 'POST'])
@admin_required
def admin_edit_product(product_id):
    product = Product.query.get_or_404(product_id)
    if request.method == 'POST':
        product.name = request.form.get('name')
        product.description = request.form.get('description')
        product.low_threshold = int(request.form.get('low_threshold', 10))
        product.price = float(request.form.get('price', 0))
        product.barcode = request.form.get('barcode')
        product.updated_at = datetime.utcnow()
        
        db.session.commit()
        flash('Product updated successfully!', 'success')
        return redirect(url_for('admin_products'))
    
    return render_template('admin_edit_product.html', product=product, datetime=datetime)

# ==================== SIMPLE TEMPLATES FOR MISSING FILES ====================

@app.route('/admin/products/view')
@admin_required
def admin_products_view():
    products = Product.query.all()
    return render_template('admin_products.html', products=products, datetime=datetime)

# ✅ RESTOCK ROUTE (FIXED)
@app.route('/restock/<int:product_id>', methods=['POST'])
@admin_required
def restock(product_id):
    product = Product.query.get_or_404(product_id)

    qty = request.form.get('quantity', type=int)

    if qty and qty > 0:
        product.quantity += qty
        product.updated_at = datetime.utcnow()
        db.session.commit()
        flash(f'{qty} units added to {product.name}', 'success')
    else:
        flash('Please enter a valid restock quantity.', 'warning')

    return redirect(url_for('admin_products'))

app = app

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000) 
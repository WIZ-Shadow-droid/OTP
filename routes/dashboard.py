from flask import Blueprint, render_template, session, flash, redirect, url_for
from models import db, User, Product

dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/dashboard')

@dashboard_bp.route('/')
def dashboard():
    """Staff dashboard"""
    if 'user_id' not in session:
        flash('Please login first', 'warning')
        return redirect(url_for('login_page'))
    
    user = User.query.get(session['user_id'])
    products = Product.query.all()
    total_products = Product.query.count()
    total_stock = db.session.query(db.func.sum(Product.quantity)).scalar() or 0
    
    return render_template('dashboard.html', 
                         user=user, 
                         products=products,
                         total_products=total_products,
                         total_stock=total_stock)
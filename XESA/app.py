from flask import Flask, render_template, request, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os

from flask_session import Session
from flask_session_captcha import Captcha

app = Flask(__name__)
app.secret_key = 'offx_cart_secret_key' # For session management
app.config['SQLALCHEMY_DATABASE_PROVIDER'] = 'sqlite'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Session Configuration
app.config['SESSION_TYPE'] = 'sqlalchemy'
app.config['SESSION_SQLALCHEMY_TABLE'] = 'sessions'
app.config['CAPTCHA_ENABLE'] = True
app.config['CAPTCHA_LENGTH'] = 5
app.config['CAPTCHA_WIDTH'] = 160
app.config['CAPTCHA_HEIGHT'] = 60

db = SQLAlchemy(app)
app.config['SESSION_SQLALCHEMY'] = db
Session(app)
captcha = Captcha(app)

# User Model
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=True)
    mobile = db.Column(db.String(15), nullable=True)
    address = db.Column(db.Text, nullable=True)
    signup_date = db.Column(db.DateTime, default=lambda: datetime.utcnow())
    orders = db.relationship('Order', backref='user', lazy=True)

    def __repr__(self):
        return f'<User {self.username}>'

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.String(50), unique=True, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=lambda: datetime.utcnow())
    total_price = db.Column(db.Float, nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    mobile = db.Column(db.String(20), nullable=False)
    address = db.Column(db.Text, nullable=False)
    pincode = db.Column(db.String(10), nullable=False)
    payment_method = db.Column(db.String(50), default='Cash on Delivery')
    items = db.relationship('OrderItem', backref='order', lazy=True)

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    product_id = db.Column(db.Integer, nullable=False)
    product_name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Float, nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    subtotal = db.Column(db.Float, nullable=False)

# Product Data using real images from Unsplash
products = [
    {"id": 1, "name": "Classic White Shirt", "category": "shirts", "price": 1200, "image": "https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?q=80&w=400&h=500&auto=format&fit=crop"},
    {"id": 2, "name": "Denim Shirt", "category": "shirts", "price": 1500, "image": "https://images.unsplash.com/photo-1541101767792-f9b2b1c4f127?q=80&w=400&h=500&auto=format&fit=crop"},
    {"id": 3, "name": "Urban Black Hoodie", "category": "huddies", "price": 2500, "image": "https://images.unsplash.com/photo-1556821840-3a63f95609a7?q=80&w=400&h=500&auto=format&fit=crop"},
    {"id": 4, "name": "Grey Zip Hoodie", "category": "huddies", "price": 2200, "image": "https://images.unsplash.com/photo-1512436991641-6745cdb1723f?q=80&w=400&h=500&auto=format&fit=crop"},
    {"id": 5, "name": "Slim Fit Jeans", "category": "jeans", "price": 1800, "image": "https://images.unsplash.com/photo-1542272604-787c3835535d?q=80&w=400&h=500&auto=format&fit=crop"},
    {"id": 6, "name": "Ripped Blue Jeans", "category": "jeans", "price": 2000, "image": "https://images.unsplash.com/photo-1541099649105-f69ad21f3246?q=80&w=400&h=500&auto=format&fit=crop"},
    {"id": 7, "name": "Graphic T-Shirt", "category": "tshirts", "price": 800, "image": "https://images.unsplash.com/photo-1503342217505-b0a15ec3261c?q=80&w=400&h=500&auto=format&fit=crop"},
    {"id": 8, "name": "Plain Black Tee", "category": "tshirts", "price": 600, "image": "https://images.unsplash.com/photo-1521572267360-ee0c2909d518?q=80&w=400&h=500&auto=format&fit=crop"},
    {"id": 12, "name": "Premium Cotton Jeans", "category": "jeans", "price": 2200, "image": "https://images.unsplash.com/photo-1582552938357-32b906df40cb?q=80&w=400&h=500&auto=format&fit=crop"},
    {"id": 14, "name": "Heavy Wool Jacket", "category": "winterwear", "price": 5500, "image": "https://images.unsplash.com/photo-1591047139829-d91aecb6caea?q=80&w=400&h=500&auto=format&fit=crop"},
    {"id": 15, "name": "Winter Overcoat", "category": "winterwear", "price": 7500, "image": "https://images.unsplash.com/photo-1544022613-e87ca75a784a?q=80&w=400&h=500&auto=format&fit=crop"},
    {"id": 16, "name": "Wool Blend T-Shirt", "category": "tshirts", "price": 1800, "image": "https://images.unsplash.com/photo-1583743814966-8936f5b7be1a?q=80&w=400&h=500&auto=format&fit=crop"},
]

@app.route('/')
def index():
    return render_template('index.html', products=products, category="All Collection")

@app.route('/category/<name>')
def category_page(name):
    # Filter products by category
    filtered_products = [p for p in products if p['category'] == name.lower()]
    display_name = name.capitalize()
    if name.lower() == 'huddies': # Handle spelling variation if needed, or keep as user requested
         display_name = "Hoodies"
    
    return render_template('index.html', products=filtered_products, category=display_name)

@app.route('/search')
def search():
    query = request.args.get('q', '').strip().lower()
    if not query:
        return redirect(url_for('index'))
    
    # Store search history
    if 'recent_searches' not in session:
        session['recent_searches'] = []
    
    # Update history: unique and max 5
    history = session['recent_searches']
    if query in history:
        history.remove(query) # Move to front if exists
    history.insert(0, query)
    session['recent_searches'] = history[:5]
    session.modified = True
    
    results = [p for p in products if query in p['name'].lower() or query in p['category'].lower()]
    return render_template('index.html', products=results, category=f"Search Results for '{query}'")

@app.route('/login', methods=['GET', 'POST'])
def login_page():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        captcha_valid = captcha.validate()
        
        user = User.query.filter_by(username=username, password=password).first()
        if user and captcha_valid:
            session['user'] = {'username': user.username, 'id': user.id}
            
            # Log login event to file
            with open('login_history.txt', 'a') as f:
                f.write(f"USER: {user.username} | TIME: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                
            return redirect(url_for('index'))
        
        error_msg = "Invalid credentials"
        if not captcha_valid:
            error_msg = "Invalid CAPTCHA"
        elif not user:
            error_msg = "Invalid credentials"
            
        return render_template('login.html', error=error_msg)
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup_page():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        email = request.form.get('email')
        mobile = request.form.get('mobile')
        
        if len(password) < 3:
            return render_template('signup.html', error="Password must be at least 3 letters")
        
        if not captcha.validate():
            return render_template('signup.html', error="Invalid CAPTCHA")
            
        if User.query.filter_by(username=username).first():
            return render_template('signup.html', error="Username already exists")
            
        new_user = User(
            username=username, 
            password=password,
            email=email,
            mobile=mobile
        )
        db.session.add(new_user)
        db.session.commit()
        
        session['user'] = {
            'username': username,
            'email': email,
            'mobile': mobile
        }
        return redirect(url_for('index'))
    return render_template('signup.html')

@app.route('/logout')
def logout():
    session.pop('user', None)
    session.pop('cart', None)
    return redirect(url_for('index'))

@app.route('/add_to_cart/<int:product_id>')
def add_to_cart(product_id):
    if 'cart' not in session:
        session['cart'] = {} # Using dict: {id: quantity}
    
    cart = session['cart']
    str_id = str(product_id)
    if str_id in cart:
        cart[str_id] += 1
    else:
        cart[str_id] = 1
    
    session['cart'] = cart
    session.modified = True
    
    return redirect(request.referrer or url_for('cart_page'))

@app.route('/remove_from_cart/<int:product_id>')
def remove_from_cart(product_id):
    if 'cart' in session:
        cart = session['cart']
        str_id = str(product_id)
        if str_id in cart:
            cart[str_id] -= 1
            if cart[str_id] <= 0:
                cart.pop(str_id)
            session['cart'] = cart
            session.modified = True
    
    return redirect(request.referrer or url_for('cart_page'))
@app.route('/api/update_cart/<action>/<int:product_id>')
def api_update_cart(action, product_id):
    if 'cart' not in session:
        session['cart'] = {}
    
    cart = session['cart']
    str_id = str(product_id)
    
    if action == 'add':
        cart[str_id] = cart.get(str_id, 0) + 1
    elif action == 'remove':
        if str_id in cart:
            cart[str_id] -= 1
            if cart[str_id] <= 0:
                cart.pop(str_id)
    
    session['cart'] = cart
    session.modified = True
    
    # Return current qty and total cart count
    return {
        'qty': cart.get(str_id, 0),
        'cart_count': sum(cart.values())
    }

@app.route('/cart')
def cart_page():
    cart = session.get('cart', {})
    cart_items = []
    total_price = 0
    
    for pid, qty in cart.items():
        product = next((p for p in products if p['id'] == int(pid)), None)
        if product:
            item = product.copy()
            item['quantity'] = qty
            item['subtotal'] = product['price'] * qty
            cart_items.append(item)
            total_price += item['subtotal']
            
    return render_template('cart.html', items=cart_items, total=total_price)

@app.route('/buy/<int:product_id>')
def buy_now(product_id):
    if 'user' not in session:
        return redirect(url_for('signup_page'))
        
    session['cart'] = {str(product_id): 1}
    session.modified = True
    
    return redirect(url_for('checkout_page'))

from datetime import datetime

@app.route('/checkout', methods=['GET', 'POST'])
def checkout_page():
    if 'user' not in session:
        return redirect(url_for('signup_page'))
        
    cart = session.get('cart', {})
    if not cart:
        return redirect(url_for('index'))

    # Load user data for default values
    username = session['user']['username']
    user = User.query.filter_by(username=username).first()

    if request.method == 'POST':
        if not captcha.validate():
            # Prepare cart items for re-rendering checkout with error
            order_items = []
            total_price = 0
            for pid, qty in cart.items():
                product = next((p for p in products if p['id'] == int(pid)), None)
                if product:
                    item = product.copy()
                    item['quantity'] = qty
                    item['subtotal'] = product['price'] * qty
                    order_items.append(item)
                    total_price += item['subtotal']
            return render_template('checkout.html', items=order_items, total=total_price, user=user, error="Invalid CAPTCHA")

        # Get delivery info from form
        delivery_info = {
            'full_name': request.form.get('full_name'),
            'mobile': request.form.get('mobile'),
            'address': request.form.get('address'),
            'pincode': request.form.get('pincode'),
            'payment_method': request.form.get('payment_method', 'Cash on Delivery')
        }

        # Save order to database
        new_order = Order(
            order_id=f"ORD-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            user_id=user.id,
            total_price=0, # Will update after adding items
            full_name=delivery_info['full_name'],
            mobile=delivery_info['mobile'],
            address=delivery_info['address'],
            pincode=delivery_info['pincode'],
            payment_method=delivery_info['payment_method']
        )
        db.session.add(new_order)
        db.session.flush() # Get new_order.id

        total_price = 0
        order_items_list = []
        for pid, qty in cart.items():
            product = next((p for p in products if p['id'] == int(pid)), None)
            if product:
                subtotal = product['price'] * qty
                item = OrderItem(
                    order_id=new_order.id,
                    product_id=product['id'],
                    product_name=product['name'],
                    price=product['price'],
                    quantity=qty,
                    subtotal=subtotal
                )
                db.session.add(item)
                total_price += subtotal
                
                # For success page session storage (UI display)
                item_dict = product.copy()
                item_dict['quantity'] = qty
                item_dict['subtotal'] = subtotal
                order_items_list.append(item_dict)

        new_order.total_price = total_price
        db.session.commit()
        
        # Construct session order for success page backward compatibility
        order_summary = {
            'order_id': new_order.order_id,
            'timestamp': new_order.timestamp.strftime("%b %d, %Y - %I:%M %p"),
            'items': order_items_list,
            'total': total_price,
            'delivery': delivery_info
        }
        
        session['last_order'] = order_summary
        session.pop('cart', None)
        session.modified = True
        
        return redirect(url_for('success_page'))

    # Prepare cart summary for GET request
    order_items = []
    total_price = 0
    for pid, qty in cart.items():
        product = next((p for p in products if p['id'] == int(pid)), None)
        if product:
            item = product.copy()
            item['quantity'] = qty
            item['subtotal'] = product['price'] * qty
            order_items.append(item)
            total_price += item['subtotal']

    return render_template('checkout.html', items=order_items, total=total_price, user=user)

@app.route('/success')
def success_page():
    order = session.get('last_order')
    if not order:
        return redirect(url_for('index'))
    return render_template('success.html', order=order)

@app.route('/orders')
def orders_page():
    if 'user' not in session:
        return redirect(url_for('login_page'))
    
    user_id = session['user'].get('id')
    orders = Order.query.filter_by(user_id=user_id).order_by(Order.timestamp.desc()).all()
    
    formatted_orders = []
    for o in orders:
        items = []
        for i in o.items:
            prod = next((p for p in products if p['id'] == i.product_id), None)
            items.append({
                'name': i.product_name,
                'price': i.price,
                'quantity': i.quantity,
                'subtotal': i.subtotal,
                'image': prod['image'] if prod else ''
            })
        formatted_orders.append({
            'order_id': o.order_id,
            'timestamp': o.timestamp.strftime("%b %d, %Y - %I:%M %p"),
            'total': o.total_price,
            'items': items,
            'delivery': {
                'full_name': o.full_name,
                'address': o.address,
                'mobile': o.mobile
            }
        })
    return render_template('orders.html', orders=formatted_orders)

@app.route('/admin')
@app.route('/admin/users')
def admin_dashboard():
    # Restrict to admin user only
    if 'user' not in session or session['user'].get('username') != 'admin':
        return redirect(url_for('login_page', error="Admin access required"))
        
    all_users = User.query.all()
    all_orders = Order.query.order_by(Order.timestamp.desc()).all()
    
    # Read login logs from file
    logs = []
    try:
        if os.path.exists('login_history.txt'):
            with open('login_history.txt', 'r') as f:
                logs = f.readlines()
            logs.reverse()
    except Exception as e:
        logs = [f"Error reading logs: {str(e)}"]
        
    return render_template('admin_dashboard.html', users=all_users, logs=logs, orders=all_orders)

@app.route('/clear_cart')
def clear_cart():
    session.pop('cart', None)
    session.modified = True
    return redirect(url_for('cart_page'))

@app.route('/clear_history')
def clear_history():
    session.pop('recent_searches', None)
    session.modified = True
    return redirect(request.referrer or url_for('index'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5000, host='0.0.0.0')

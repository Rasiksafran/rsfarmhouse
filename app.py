from flask import Flask, render_template, request, redirect, url_for, jsonify, session
from pymongo import MongoClient
from datetime import datetime
import os

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'

# Login credentials
VALID_USERNAME = os.getenv('APP_USERNAME', 'rsfarmhouse')
VALID_PASSWORD = os.getenv('APP_PASSWORD', 'safran1234')

@app.before_request
def require_login():
    if request.endpoint in ('login', 'logout', 'static'):
        return
    if 'user' not in session:
        return redirect(url_for('login'))

# Context processor to inject current datetime into all templates
@app.context_processor
def inject_now():
    return {'now': datetime.now()}

# MongoDB Connection
MONGO_URI = 'mongodb://localhost:27017/'
DATABASE_NAME = 'RS_shop_db'
COLLECTION_NAME = 'customers'

try:
    client = MongoClient(MONGO_URI)
    db = client[DATABASE_NAME]
    customers_collection = db[COLLECTION_NAME]
    print("[OK] Connected to MongoDB successfully!")
except Exception as e:
    print(f"[ERROR] MongoDB Connection Error: {e}")
    print("Make sure MongoDB is running on localhost:27017")


# ==================== HELPER FUNCTIONS ====================

def calculate_totals(items):
    """Calculate total amount and other totals from items list"""
    total_amount = 0
    for item in items:
        try:
            price = float(item.get('price', 0))
            quantity = float(item.get('quantity', 0))
            item['total'] = round(price * quantity, 2)
            total_amount += item['total']
        except (ValueError, TypeError):
            item['total'] = 0
    return round(total_amount, 2)


def calculate_balance(total_amount, paid_amount):
    """Calculate balance: total - paid"""
    try:
        paid = float(paid_amount) if paid_amount else 0
        return round(total_amount - paid, 2)
    except (ValueError, TypeError):
        return total_amount


def calculate_total_paid(payment_history):
    """Calculate total paid from payment history"""
    total = 0
    if payment_history and isinstance(payment_history, list):
        for payment in payment_history:
            try:
                total += float(payment.get('amount', 0))
            except (ValueError, TypeError):
                pass
    return round(total, 2)


def merge_items(existing_items, new_items):
    """Merge new items into existing items (by item name)"""
    items_dict = {}
    
    # Add existing items to dictionary
    for item in existing_items:
        item_name = item.get('name', '').strip().lower()
        if item_name:
            items_dict[item_name] = item
    
    # Merge new items
    for item in new_items:
        item_name = item.get('name', '').strip().lower()
        if item_name:
            if item_name in items_dict:
                # Update quantity and price if provided
                try:
                    items_dict[item_name]['quantity'] = float(item.get('quantity', items_dict[item_name].get('quantity', 0)))
                    items_dict[item_name]['price'] = float(item.get('price', items_dict[item_name].get('price', 0)))
                    items_dict[item_name]['sold_at'] = datetime.now()
                except (ValueError, TypeError):
                    pass
            else:
                items_dict[item_name] = {
                    'name': item.get('name', ''),
                    'price': float(item.get('price', 0)),
                    'quantity': float(item.get('quantity', 0)),
                    'sold_at': datetime.now()
                }
    
    return list(items_dict.values())


# ==================== ROUTES ====================

@app.route('/')
def index():
    """Home page with navigation"""
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        if username == VALID_USERNAME and password == VALID_PASSWORD:
            session['user'] = username
            return redirect(url_for('index'))
        error = 'Invalid username or password'

    return render_template('login.html', error=error)

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))


@app.route('/payments', methods=['GET', 'POST'])
def payments():
    """Record payments for customers"""
    if request.method == 'GET':
        # Get all customers for dropdown
        customers = list(customers_collection.find({}, {'_id': 1, 'name': 1, 'token_number': 1, 'items': 1, 'total': 1, 'balance': 1}).sort('name', 1))
        return render_template('payments.html', customers=customers)
    
    else:  # POST - Record payment
        from bson.objectid import ObjectId
        
        customer_id = request.form.get('customer_id', '').strip()
        payment_amount_str = request.form.get('payment_amount', '0')
        payment_notes = request.form.get('payment_notes', '').strip()
        
        if not customer_id:
            customers = list(customers_collection.find({}, {'_id': 1, 'name': 1, 'token_number': 1}).sort('name', 1))
            return render_template('payments.html', customers=customers, error='Please select a customer!')

        try:
            customer = customers_collection.find_one({'_id': ObjectId(customer_id)})
            if not customer:
                customers = list(customers_collection.find({}, {'_id': 1, 'name': 1, 'token_number': 1}).sort('name', 1))
                return render_template('payments.html', customers=customers, error='Customer not found!')

            payment_amount = float(payment_amount_str)
            items = customer.get('items', [])

            if not items:
                customers = list(customers_collection.find({}, {'_id': 1, 'name': 1, 'token_number': 1}).sort('name', 1))
                return render_template('payments.html', customers=customers, error='This customer has no items to pay for!')

            # Calculate total balance
            total_balance = sum(i.get('balance', 0) for i in items)
            
            if payment_amount <= 0:
                customers = list(customers_collection.find({}, {'_id': 1, 'name': 1, 'token_number': 1}).sort('name', 1))
                return render_template('payments.html', customers=customers, error='Payment amount must be greater than 0!')
            
            if payment_amount > total_balance:
                return render_template('payments.html', 
                                     customers=list(customers_collection.find({}, {'_id': 1, 'name': 1, 'token_number': 1}).sort('name', 1)),
                                     error=f'Payment of ${payment_amount:.2f} exceeds balance of ${total_balance:.2f}!',
                                     warning=True)
            
            # Distribute payment across items (from oldest to newest)
            remaining_payment = payment_amount
            for item in items:
                if remaining_payment <= 0:
                    break
                
                item_balance = item.get('balance', 0)
                if item_balance > 0:
                    payment_for_item = min(remaining_payment, item_balance)
                    item['paid'] = round(item.get('paid', 0) + payment_for_item, 2)
                    item['balance'] = round(item['total'] - item['paid'], 2)
                    remaining_payment -= payment_for_item
            
            # Recalculate customer totals
            total_amount = sum(i['total'] for i in items)
            total_paid = sum(i['paid'] for i in items)
            balance = round(total_amount - total_paid, 2)
            
            # Add to payment history with current date/time
            payment_history = customer.get('payment_history', [])
            payment_history.append({
                'amount': payment_amount,
                'date': datetime.now(),
                'type': 'customer_payment',
                'notes': payment_notes if payment_notes else 'Payment recorded',
                'recorded_by': 'System'
            })
            
            # Update customer in database
            customers_collection.update_one(
                {'_id': ObjectId(customer_id)},
                {'$set': {
                    'items': items,
                    'payment_history': payment_history,
                    'total': total_amount,
                    'paid': total_paid,
                    'balance': balance,
                    'last_updated': datetime.now()
                }}
            )
            
            customers = list(customers_collection.find({}, {'_id': 1, 'name': 1, 'token_number': 1}))
            return render_template('payments.html', 
                                 customers=customers,
                                 success=f'✅ Payment of ${payment_amount:.2f} recorded for {customer["name"]}! Remaining balance: ${balance:.2f}',
                                 customer_id=customer_id)
        
        except ValueError:
            customers = list(customers_collection.find({}, {'_id': 1, 'name': 1, 'token_number': 1}))
            return render_template('payments.html', customers=customers, error='Invalid payment amount!')
        except Exception as e:
            customers = list(customers_collection.find({}, {'_id': 1, 'name': 1, 'token_number': 1}))
            return render_template('payments.html', customers=customers, error=f'Error recording payment: {str(e)}')


@app.route('/api/customer/<customer_id>')
def get_customer_details(customer_id):
    """Get customer details for payment recording (AJAX)"""
    from bson.objectid import ObjectId
    
    try:
        customer = customers_collection.find_one({'_id': ObjectId(customer_id)})
        if not customer:
            return jsonify({'success': False, 'error': 'Customer not found'}), 404
        
        items = customer.get('items', [])
        total_balance = sum(i.get('balance', 0) for i in items)
        total_paid = customer.get('paid', 0)
        total_amount = customer.get('total', 0)
        
        return jsonify({
            'success': True,
            'name': customer.get('name'),
            'token_number': customer.get('token_number'),
            'items': items,
            'total_amount': total_amount,
            'total_paid': total_paid,
            'total_balance': total_balance,
            'payment_history': customer.get('payment_history', [])[:5]  # Last 5 payments
        }), 200
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/add', methods=['GET', 'POST'])
def add_customer():
    """Unified: Add new customer or manage existing customer (Type 1 & 2)"""
    customer_type = request.args.get('type', 'select')  # select, new, existing
    
    if request.method == 'POST':
        customer_type = request.form.get('customer_type', 'new')
        
        # TYPE 1: NEW CUSTOMER
        if customer_type == 'new':
            customer_name = request.form.get('customer_name', '').strip()
            token_number = request.form.get('token_number', '').strip()
            phone_number = request.form.get('phone_number', '').strip()
            nic_number = request.form.get('nic_number', '').strip()
            address = request.form.get('address', '').strip()
            
            if not customer_name or not token_number or not phone_number:
                return render_template('add.html', customer_type='new', error='Customer Name, Token Number, and Phone Number are required!')
            
            # Check if customer already exists
            existing = customers_collection.find_one({
                '$or': [
                    {'name': {'$regex': f'^{customer_name}$', '$options': 'i'}},
                    {'token_number': token_number}
                ]
            })
            
            if existing:
                return render_template('add.html', customer_type='new', error=f'Customer "{customer_name}" or Token "{token_number}" already exists!')
            
            # Parse items
            items = []
            item_count = int(request.form.get('item_count', 0))
            
            for i in range(item_count):
                item_name = request.form.get(f'item_name_{i}', '').strip()
                item_price = request.form.get(f'item_price_{i}', '')
                item_qty = request.form.get(f'item_quantity_{i}', '')
                item_paid = request.form.get(f'item_paid_{i}', '')
                
                if item_name and item_price and item_qty:
                    try:
                        price = float(item_price)
                        qty = float(item_qty)
                        paid = float(item_paid) if item_paid else 0
                        total = round(price * qty, 2)
                        
                        if paid > total:
                            paid = total
                        
                        items.append({
                            'name': item_name,
                            'price': price,
                            'quantity': qty,
                            'total': total,
                            'paid': paid,
                            'balance': round(total - paid, 2),
                            'added_at': datetime.now(),
                            'sold_at': datetime.now()
                        })
                    except (ValueError, TypeError):
                        continue
            
            if not items:
                return render_template('add.html', customer_type='new', error='Please provide at least one item!')
            
            # Calculate totals
            total_amount = sum(item['total'] for item in items)
            total_paid = sum(item['paid'] for item in items)
            balance = round(total_amount - total_paid, 2)
            
            # Create new customer
            new_customer = {
                'name': customer_name,
                'token_number': token_number,
                'phone_number': phone_number,
                'nic_number': nic_number if nic_number else None,
                'address': address if address else None,
                'items': items,
                'total': total_amount,
                'paid': total_paid,
                'balance': balance,
                'payment_history': [],
                'created_at': datetime.now(),
                'last_updated': datetime.now()
            }
            
            customers_collection.insert_one(new_customer)
            return render_template('add.html', customer_type='new', success=f'✅ Customer "{customer_name}" added successfully with {len(items)} items!')
        
        # TYPE 2: EXISTING CUSTOMER
        elif customer_type == 'existing':
            from bson.objectid import ObjectId
            
            action = request.form.get('action', '')
            customer_id = request.form.get('customer_id', '')
            
            if not customer_id:
                return render_template('add.html', customer_type='existing', error='No customer selected!')
            
            try:
                customer = customers_collection.find_one({'_id': ObjectId(customer_id)})
                if not customer:
                    return render_template('add.html', customer_type='existing', error='Customer not found!')
                
                if action == 'add_item':
                    item_name = request.form.get('new_item_name', '').strip()
                    item_price = request.form.get('new_item_price', '')
                    item_qty = request.form.get('new_item_quantity', '')
                    item_paid = request.form.get('new_item_paid', '')
                    
                    if not item_name or not item_price or not item_qty:
                        return render_template('add.html', customer_type='existing', error='Item Name, Price, and Quantity are required!')
                    
                    try:
                        price = float(item_price)
                        qty = float(item_qty)
                        paid = float(item_paid) if item_paid else 0
                        total = round(price * qty, 2)
                        
                        if paid > total:
                            paid = total
                        
                        new_item = {
                            'name': item_name,
                            'price': price,
                            'quantity': qty,
                            'total': total,
                            'paid': paid,
                            'balance': round(total - paid, 2),
                            'added_at': datetime.now(),
                            'sold_at': datetime.now()
                        }
                        
                        items = customer.get('items', [])
                        items.append(new_item)
                        
                        total_amount = sum(i['total'] for i in items)
                        total_paid = sum(i['paid'] for i in items)
                        balance = round(total_amount - total_paid, 2)
                        
                        customers_collection.update_one(
                            {'_id': ObjectId(customer_id)},
                            {'$set': {
                                'items': items,
                                'total': total_amount,
                                'paid': total_paid,
                                'balance': balance,
                                'last_updated': datetime.now()
                            }}
                        )
                        
                        return render_template('add.html', customer_type='existing', success=f'✅ Item "{item_name}" added to {customer["name"]}!')
                    except (ValueError, TypeError) as e:
                        return render_template('add.html', customer_type='existing', error=f'Invalid price or quantity: {str(e)}')
                
                elif action == 'add_payment':
                    item_index = int(request.form.get('item_index', -1))
                    payment_amount = request.form.get('payment_amount', '0')
                    payment_notes = request.form.get('payment_notes', '')
                    
                    if item_index < 0:
                        return render_template('add.html', customer_type='existing', error='Please select an item!')
                    
                    try:
                        payment_amount = float(payment_amount)
                        items = customer.get('items', [])
                        
                        if item_index >= len(items):
                            return render_template('add.html', customer_type='existing', error='Invalid item!')
                        
                        item = items[item_index]
                        
                        if payment_amount > item['balance']:
                            payment_amount = item['balance']
                        
                        item['paid'] = round(item['paid'] + payment_amount, 2)
                        item['balance'] = round(item['total'] - item['paid'], 2)
                        
                        total_amount = sum(i['total'] for i in items)
                        total_paid = sum(i['paid'] for i in items)
                        balance = round(total_amount - total_paid, 2)
                        
                        payment_history = customer.get('payment_history', [])
                        payment_history.append({
                            'item_name': item['name'],
                            'amount': payment_amount,
                            'date': datetime.now(),
                            'notes': payment_notes if payment_notes else ''
                        })
                        
                        customers_collection.update_one(
                            {'_id': ObjectId(customer_id)},
                            {'$set': {
                                'items': items,
                                'payment_history': payment_history,
                                'total': total_amount,
                                'paid': total_paid,
                                'balance': balance,
                                'last_updated': datetime.now()
                            }}
                        )
                        
                        return render_template('add.html', customer_type='existing', success=f'✅ Payment of ${payment_amount:.2f} recorded!')
                    except (ValueError, TypeError) as e:
                        return render_template('add.html', customer_type='existing', error=f'Invalid payment amount: {str(e)}')
            
            except Exception as e:
                return render_template('add.html', customer_type='existing', error=f'Error: {str(e)}')
    
    return render_template('add.html', customer_type=customer_type)


@app.route('/add_customer', methods=['GET', 'POST'])
def add_customer_form():
    """Add NEW customer - customer details only (no items)"""
    if request.method == 'POST':
        customer_name = request.form.get('customer_name', '').strip()
        token_number = request.form.get('token_number', '').strip()
        phone_number = request.form.get('phone_number', '').strip()
        nic_number = request.form.get('nic_number', '').strip()
        
        # Validate required fields
        if not customer_name or not token_number or not phone_number:
            return render_template('add_customer.html', error='❌ Customer Name, Token Number, and Phone Number are required!')
        
        # Check if token number already exists (MUST be unique)
        existing_token = customers_collection.find_one({'token_number': token_number})
        if existing_token:
            return render_template('add_customer.html', error=f'❌ Token Number "{token_number}" already exists! Please use a unique token.')
        
        # Create new customer with NO items initially
        new_customer = {
            'name': customer_name,
            'token_number': token_number,
            'phone_number': phone_number,
            'nic_number': nic_number if nic_number else None,
            'items': [],
            'total': 0,
            'paid': 0,
            'balance': 0,
            'payment_history': [],
            'created_at': datetime.now(),
            'last_updated': datetime.now()
        }
        
        customers_collection.insert_one(new_customer)
        return render_template('add_customer.html', success=f'✅ Customer "{customer_name}" (Token: {token_number}) created successfully! Now go to "Add Items" to add purchases.')
    
    return render_template('add_customer.html')


@app.route('/add_items', methods=['GET', 'POST'])
def add_items():
    """Add items to an existing customer - find by token, then add items"""
    from bson.objectid import ObjectId
    
    customer = None
    error = None
    success = None
    
    if request.method == 'POST':
        action = request.form.get('action', '')
        
        # STEP 1: Find customer by token number
        if action == 'find_customer':
            token_number = request.form.get('token_number', '').strip()
            
            if not token_number:
                error = '❌ Please enter a Token Number!'
            else:
                customer = customers_collection.find_one({'token_number': token_number})
                if not customer:
                    error = f'❌ No customer found with Token Number "{token_number}"!'
                else:
                    # Return customer data to display
                    return render_template('add_items.html', customer=customer, found_customer=True)
        
        # STEP 2: Add items to customer
        elif action == 'add_items':
            customer_id = request.form.get('customer_id', '')
            
            if not customer_id:
                error = '❌ Customer ID not found! Please find the customer again.'
            else:
                try:
                    customer = customers_collection.find_one({'_id': ObjectId(customer_id)})
                    if not customer:
                        error = '❌ Customer not found!'
                    else:
                        # Parse items from form
                        items_to_add = []
                        item_count = int(request.form.get('item_count', 0))
                        
                        if item_count == 0:
                            error = '❌ Please add at least one item!'
                        else:
                            for i in range(item_count):
                                item_name = request.form.get(f'item_name_{i}', '').strip()
                                item_price = request.form.get(f'item_price_{i}', '')
                                item_qty = request.form.get(f'item_quantity_{i}', '')
                                
                                if item_name and item_price and item_qty:
                                    try:
                                        price = float(item_price)
                                        qty = float(item_qty)
                                        total = round(price * qty, 2)
                                        
                                        items_to_add.append({
                                            'name': item_name,
                                            'price': price,
                                            'quantity': qty,
                                            'total': total,
                                            'paid': 0,
                                            'balance': total,
                                            'added_at': datetime.now(),
                                            'sold_at': datetime.now()
                                        })
                                    except (ValueError, TypeError):
                                        continue
                            
                            if not items_to_add:
                                error = '❌ No valid items to add! Please check your input.'
                            else:
                                # Append items to customer
                                items = customer.get('items', [])
                                items.extend(items_to_add)
                                
                                # Recalculate totals - only sum up item totals (no payment processing during item add)
                                total_amount = sum(i.get('total', 0) for i in items)
                                # Don't add payments during item addition - payments handled separately
                                total_paid = customer.get('paid', 0)  # Keep existing payments
                                balance = round(total_amount - total_paid, 2)
                                
                                # Update customer
                                customers_collection.update_one(
                                    {'_id': ObjectId(customer_id)},
                                    {'$set': {
                                        'items': items,
                                        'total': total_amount,
                                        'paid': total_paid,
                                        'balance': balance,
                                        'last_updated': datetime.now()
                                    }}
                                )
                                
                                success = f'✅ Successfully added {len(items_to_add)} item(s) to {customer["name"]}!'
                                customer = customers_collection.find_one({'_id': ObjectId(customer_id)})
                
                except Exception as e:
                    error = f'❌ Error adding items: {str(e)}'
    
    return render_template('add_items.html', customer=customer, error=error, success=success)


@app.route('/existing_customer', methods=['GET', 'POST'])
def manage_existing_customer():
    """Type 2: Manage EXISTING customer (add items/payments)"""
    if request.method == 'POST':
        from bson.objectid import ObjectId
        
        action = request.form.get('action', '')
        customer_id = request.form.get('customer_id', '')
        
        if not customer_id:
            return render_template('existing_customer.html', error='No customer selected!')
        
        try:
            customer = customers_collection.find_one({'_id': ObjectId(customer_id)})
            if not customer:
                return render_template('existing_customer.html', error='Customer not found!')
            
            # ACTION 1: Add new item to existing customer
            if action == 'add_item':
                item_name = request.form.get('new_item_name', '').strip()
                item_price = request.form.get('new_item_price', '')
                item_qty = request.form.get('new_item_quantity', '')
                item_paid = request.form.get('new_item_paid', '')
                
                if not item_name or not item_price or not item_qty:
                    return render_template('existing_customer.html', error='Item Name, Price, and Quantity are required!')
                
                try:
                    price = float(item_price)
                    qty = float(item_qty)
                    paid = float(item_paid) if item_paid else 0
                    total = round(price * qty, 2)
                    
                    if paid > total:
                        paid = total
                    
                    new_item = {
                        'name': item_name,
                        'price': price,
                        'quantity': qty,
                        'total': total,
                        'paid': paid,
                        'balance': round(total - paid, 2),
                        'added_at': datetime.now(),
                        'sold_at': datetime.now(),
                        'sold_at': datetime.now()
                    }
                    
                    # Add item to customer
                    items = customer.get('items', [])
                    items.append(new_item)
                    
                    # Recalculate totals
                    total_amount = sum(i['total'] for i in items)
                    total_paid = sum(i['paid'] for i in items)
                    balance = round(total_amount - total_paid, 2)
                    
                    customers_collection.update_one(
                        {'_id': ObjectId(customer_id)},
                        {'$set': {
                            'items': items,
                            'total': total_amount,
                            'paid': total_paid,
                            'balance': balance,
                            'last_updated': datetime.now()
                        }}
                    )
                    
                    return render_template('existing_customer.html', success=f'✅ Item "{item_name}" added to {customer["name"]}!')
                except (ValueError, TypeError) as e:
                    return render_template('existing_customer.html', error=f'Invalid price or quantity: {str(e)}')
            
            # ACTION 2: Record payment against specific item
            elif action == 'add_payment':
                item_index = int(request.form.get('item_index', -1))
                payment_amount = request.form.get('payment_amount', '0')
                payment_notes = request.form.get('payment_notes', '')
                
                if item_index < 0:
                    return render_template('existing_customer.html', error='Please select an item!')
                
                try:
                    payment_amount = float(payment_amount)
                    items = customer.get('items', [])
                    
                    if item_index >= len(items):
                        return render_template('existing_customer.html', error='Invalid item!')
                    
                    item = items[item_index]
                    
                    # Prevent overpayment
                    if payment_amount > item['balance']:
                        payment_amount = item['balance']
                    
                    # Update item
                    item['paid'] = round(item['paid'] + payment_amount, 2)
                    item['balance'] = round(item['total'] - item['paid'], 2)
                    
                    # Recalculate customer totals
                    total_amount = sum(i['total'] for i in items)
                    total_paid = sum(i['paid'] for i in items)
                    balance = round(total_amount - total_paid, 2)
                    
                    # Add to payment history
                    payment_history = customer.get('payment_history', [])
                    payment_history.append({
                        'item_name': item['name'],
                        'amount': payment_amount,
                        'date': datetime.now(),
                        'notes': payment_notes if payment_notes else ''
                    })
                    
                    customers_collection.update_one(
                        {'_id': ObjectId(customer_id)},
                        {'$set': {
                            'items': items,
                            'payment_history': payment_history,
                            'total': total_amount,
                            'paid': total_paid,
                            'balance': balance,
                            'last_updated': datetime.now()
                        }}
                    )
                    
                    return render_template('existing_customer.html', success=f'✅ Payment of ${payment_amount:.2f} recorded for {customer["name"]}!')
                
                except (ValueError, TypeError) as e:
                    return render_template('existing_customer.html', error=f'Invalid payment amount: {str(e)}')
        
        except Exception as e:
            return render_template('existing_customer.html', error=f'Error: {str(e)}')
    
    return render_template('existing_customer.html')


@app.route('/search', methods=['GET', 'POST'])
def search_customer():
    """Search customer by name or token number"""
    customers = []
    search_query = ''
    
    if request.method == 'POST':
        search_query = request.form.get('search_query', '').strip()
        
        if search_query:
            # Search by name, token number, or phone number (case-insensitive)
            customers = list(customers_collection.find({
                '$or': [
                    {'name': {'$regex': search_query, '$options': 'i'}},
                    {'token_number': {'$regex': search_query, '$options': 'i'}},
                    {'phone_number': {'$regex': search_query, '$options': 'i'}}
                ]
            }))
            
            # Add item totals if not present
            for customer in customers:
                if 'items' in customer:
                    for item in customer['items']:
                        if 'total' not in item:
                            item['total'] = round(float(item.get('price', 0)) * float(item.get('quantity', 0)), 2)
    
    return render_template('search.html', customers=customers, search_query=search_query)


@app.route('/search_customer_by_token/<token>', methods=['GET'])
def search_by_token(token):
    """API endpoint to search customer by token number"""
    try:
        customer = customers_collection.find_one({'token_number': token})
        if customer:
            customer['_id'] = str(customer['_id'])
            return jsonify(customer)
        else:
            return jsonify({'error': 'Customer not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 400


@app.route('/bill/<customer_id>')
def show_bill(customer_id):
    """Display bill for a specific customer"""
    from bson.objectid import ObjectId
    
    try:
        customer = customers_collection.find_one({'_id': ObjectId(customer_id)})
        if not customer:
            return render_template('bill.html', error='Customer not found!'), 404
        
        # Ensure items have totals calculated
        if 'items' in customer:
            for item in customer['items']:
                if 'total' not in item:
                    item['total'] = round(float(item.get('price', 0)) * float(item.get('quantity', 0)), 2)
        
        return render_template('bill.html', customer=customer)
    except Exception as e:
        return render_template('bill.html', error=f'Error loading bill: {str(e)}'), 400


@app.route('/bills')
def show_all_bills():
    """Display all customer bills"""
    try:
        customers = list(customers_collection.find())
        
        # Ensure all customers have items with totals
        for customer in customers:
            if 'items' in customer:
                for item in customer['items']:
                    if 'total' not in item:
                        item['total'] = round(float(item.get('price', 0)) * float(item.get('quantity', 0)), 2)
        
        return render_template('bills.html', customers=customers)
    except Exception as e:
        return render_template('bills.html', error=f'Error loading bills: {str(e)}', customers=[])


@app.route('/delete/<customer_id>', methods=['POST'])
def delete_customer(customer_id):
    """Delete a customer record"""
    from bson.objectid import ObjectId
    
    try:
        result = customers_collection.delete_one({'_id': ObjectId(customer_id)})
        if result.deleted_count > 0:
            return redirect(url_for('show_all_bills'))
        else:
            return render_template('bills.html', error='Customer not found!'), 404
    except Exception as e:
        return render_template('bills.html', error=f'Error deleting customer: {str(e)}'), 400


@app.route('/edit/<customer_id>', methods=['GET', 'POST'])
def edit_customer(customer_id):
    """Edit customer details and add payments"""
    from bson.objectid import ObjectId
    
    try:
        customer = customers_collection.find_one({'_id': ObjectId(customer_id)})
        if not customer:
            return redirect(url_for('show_all_bills'))
        
        if request.method == 'POST':
            # Get verification data
            verify_name = request.form.get('verify_name', '').strip()
            verify_token = request.form.get('verify_token', '').strip()
            
            # Get new payment data
            new_payment_amount = request.form.get('new_payment_amount', '0')
            payment_date = request.form.get('payment_date', '')
            payment_notes = request.form.get('payment_notes', '')
            
            # Verify customer name match
            if verify_name.lower() != customer.get('name', '').lower():
                return render_template('edit.html', customer=customer, error='❌ Customer name does not match!'), 400
            
            # Verify token number match
            if verify_token != customer.get('token_number', ''):
                return render_template('edit.html', customer=customer, error='❌ Token number does not match!'), 400
            
            try:
                new_payment_amount = float(new_payment_amount) if new_payment_amount else 0
            except ValueError:
                new_payment_amount = 0
            
            # Get existing payment history
            payment_history = customer.get('payment_history', [])
            
            # Add new payment if amount > 0
            if new_payment_amount > 0:
                new_payment = {
                    'amount': new_payment_amount,
                    'date': datetime.strptime(payment_date, '%Y-%m-%d') if payment_date else datetime.now(),
                    'notes': payment_notes if payment_notes else ''
                }
                payment_history.append(new_payment)
            
            # Calculate totals
            total_amount = customer.get('total', 0)
            total_paid = calculate_total_paid(payment_history)
            balance = calculate_balance(total_amount, total_paid)
            
            # Update customer
            customers_collection.update_one(
                {'_id': ObjectId(customer_id)},
                {
                    '$set': {
                        'payment_history': payment_history,
                        'balance': balance,
                        'last_updated': datetime.now()
                    }
                }
            )
            
            return redirect(url_for('show_bill', customer_id=customer_id))
        
        return render_template('edit.html', customer=customer)
    except Exception as e:
        return render_template('edit.html', error=f'Error: {str(e)}'), 400


@app.route('/api/bills')
def api_get_bills():
    """API endpoint to get all bills as JSON (for dropdowns)"""
    try:
        customers = list(customers_collection.find())
        
        # Convert ObjectId to string for JSON serialization
        for customer in customers:
            customer['_id'] = str(customer['_id'])
        
        return jsonify(customers)
    except Exception as e:
        return jsonify({'error': str(e)}), 400


@app.route('/api/get_bills')
def api_get_bills_alt():
    """Alternative API endpoint - same as /api/bills"""
    return api_get_bills()


# ==================== UNIFIED BILLING SYSTEM ROUTES ====================

@app.route('/complete', methods=['GET'])
def complete_billing():
    """Render the complete unified billing form with all 3 sections"""
    return render_template('complete_billing.html')


@app.route('/new_customer', methods=['POST'])
def new_customer():
    """Create a new customer - customer details only (no items)"""
    customer_name = request.form.get('customer_name', '').strip()
    token_number = request.form.get('token_number', '').strip()
    phone_number = request.form.get('phone_number', '').strip()
    nic_number = request.form.get('nic_number', '').strip()
    address = request.form.get('address', '').strip()
    
    # Validate required fields
    if not customer_name or not token_number or not phone_number:
        return render_template('complete_billing.html', error='Customer Name, Token Number, and Phone Number are required!')
    
    # Check if token number already exists (MUST be unique)
    existing_token = customers_collection.find_one({'token_number': token_number})
    if existing_token:
        return render_template('complete_billing.html', error=f'Token Number "{token_number}" already exists! Please use a unique token.')
    
    # Create new customer with NO items initially
    new_customer = {
        'name': customer_name,
        'token_number': token_number,
        'phone_number': phone_number,
        'nic_number': nic_number if nic_number else None,
        'address': address if address else None,
        'items': [],
        'total': 0,
        'paid': 0,
        'balance': 0,
        'payment_history': [],
        'created_at': datetime.now(),
        'last_updated': datetime.now()
    }
    
    customers_collection.insert_one(new_customer)
    return render_template('complete_billing.html', success=f'Customer "{customer_name}" (Token: {token_number}) created successfully! Now select them from Add Items section to add purchases.')


@app.route('/add_items_to_customer', methods=['POST'])
def add_items_to_customer():
    """Add multiple items to an existing customer"""
    from bson.objectid import ObjectId
    
    customer_id = request.form.get('customer_id', '').strip()
    
    if not customer_id:
        return render_template('complete_billing.html', error='No customer selected!')
    
    try:
        customer = customers_collection.find_one({'_id': ObjectId(customer_id)})
        if not customer:
            return render_template('complete_billing.html', error='Customer not found!')
        
        # Parse items from form
        items_to_add = []
        item_count = 0
        
        # Count how many item rows were submitted
        form_keys = request.form.keys()
        for key in form_keys:
            if key.startswith('item_name_'):
                item_count = max(item_count, int(key.split('_')[-1]) + 1)
        
        if item_count == 0:
            return render_template('complete_billing.html', error='Please add at least one item!')
        
        # Process each item
        for i in range(item_count):
            item_name = request.form.get(f'item_name_{i}', '').strip()
            item_price_str = request.form.get(f'item_price_{i}', '')
            item_qty_str = request.form.get(f'item_quantity_{i}', '')
            
            # Skip empty rows
            if not item_name or not item_price_str or not item_qty_str:
                continue
            
            try:
                price = float(item_price_str)
                qty = float(item_qty_str)
                total = round(price * qty, 2)
                
                items_to_add.append({
                    'name': item_name,
                    'price': price,
                    'quantity': qty,
                    'total': total,
                    'paid': 0,
                    'balance': total,
                    'added_at': datetime.now()
                })
            except (ValueError, TypeError):
                continue
        
        if not items_to_add:
            return render_template('complete_billing.html', error='No valid items found! Please check your input.')
        
        # Append items to customer
        items = customer.get('items', [])
        items.extend(items_to_add)
        
        # Recalculate totals - only sum up item totals (payments handled separately)
        total_amount = sum(i.get('total', 0) for i in items)
        total_paid = customer.get('paid', 0)  # Keep existing payments
        balance = round(total_amount - total_paid, 2)
        
        # Update customer
        customers_collection.update_one(
            {'_id': ObjectId(customer_id)},
            {'$set': {
                'items': items,
                'total': total_amount,
                'paid': total_paid,
                'balance': balance,
                'last_updated': datetime.now()
            }}
        )
        
        return render_template('complete_billing.html', success=f'Successfully added {len(items_to_add)} item(s) to {customer["name"]}! Now you can record payment in Section 3.')
    
    except Exception as e:
        return render_template('complete_billing.html', error=f'Error adding items: {str(e)}')


@app.route('/record_payment', methods=['POST'])
def record_payment():
    """Record a payment against a specific item for a customer"""
    from bson.objectid import ObjectId
    
    customer_id = request.form.get('customer_id', '').strip()
    item_index_str = request.form.get('item_index', '')
    payment_amount_str = request.form.get('payment_amount', '0')
    payment_notes = request.form.get('payment_notes', '').strip()
    
    if not customer_id:
        return render_template('complete_billing.html', error='No customer selected!')
    
    if not item_index_str:
        return render_template('complete_billing.html', error='Please select an item to pay!')
    
    try:
        customer = customers_collection.find_one({'_id': ObjectId(customer_id)})
        if not customer:
            return render_template('complete_billing.html', error='Customer not found!')
        
        item_index = int(item_index_str)
        payment_amount = float(payment_amount_str)
        
        items = customer.get('items', [])
        
        if item_index < 0 or item_index >= len(items):
            return render_template('complete_billing.html', error='Invalid item selected!')
        
        item = items[item_index]
        
        # Prevent overpayment on this item
        if payment_amount > item['balance']:
            payment_amount = item['balance']
        
        if payment_amount <= 0:
            return render_template('complete_billing.html', error='Payment amount must be greater than 0!')
        
        # Update item payment
        item['paid'] = round(item['paid'] + payment_amount, 2)
        item['balance'] = round(item['total'] - item['paid'], 2)
        
        # Recalculate customer totals
        total_amount = sum(i['total'] for i in items)
        total_paid = sum(i['paid'] for i in items)
        balance = round(total_amount - total_paid, 2)
        
        # Add to payment history
        payment_history = customer.get('payment_history', [])
        payment_history.append({
            'item_name': item['name'],
            'amount': payment_amount,
            'date': datetime.now(),
            'notes': payment_notes if payment_notes else ''
        })
        
        # Update customer
        customers_collection.update_one(
            {'_id': ObjectId(customer_id)},
            {'$set': {
                'items': items,
                'payment_history': payment_history,
                'total': total_amount,
                'paid': total_paid,
                'balance': balance,
                'last_updated': datetime.now()
            }}
        )
        
        return render_template('complete_billing.html', success=f'Payment of ${payment_amount:.2f} recorded for {item["name"]} ({customer["name"]})!')
    
    except ValueError:
        return render_template('complete_billing.html', error='Invalid input: Check payment amount and item selection!')
    except Exception as e:
        return render_template('complete_billing.html', error=f'Error recording payment: {str(e)}')


@app.route('/unified_transaction', methods=['POST'])
def unified_transaction():
    """
    Unified transaction route handling three scenarios:
    1. Save only newly purchased items
    2. Record only a payment (without adding items)
    3. Save both new items and a payment together
    """
    from bson.objectid import ObjectId
    
    try:
        customer_id = request.form.get('customer_id', '').strip()
        
        if not customer_id:
            return jsonify({'success': False, 'error': 'No customer selected!'}), 400
        
        # Retrieve customer from database
        customer = customers_collection.find_one({'_id': ObjectId(customer_id)})
        if not customer:
            return jsonify({'success': False, 'error': 'Customer not found!'}), 404
        
        # ============ PARSE ITEMS FROM FORM ============
        items_to_add = []
        item_count = 0
        
        # Count how many item rows were submitted
        form_keys = request.form.keys()
        for key in form_keys:
            if key.startswith('item_name_'):
                item_count = max(item_count, int(key.split('_')[-1]) + 1)
        
        # Process each item row
        for i in range(item_count):
            item_name = request.form.get(f'item_name_{i}', '').strip()
            item_price_str = request.form.get(f'item_price_{i}', '')
            item_qty_str = request.form.get(f'item_quantity_{i}', '')
            
            # Skip empty rows
            if not item_name or not item_price_str or not item_qty_str:
                continue
            
            try:
                price = float(item_price_str)
                qty = float(item_qty_str)
                
                # Skip items with zero quantity or price
                if price <= 0 or qty <= 0:
                    continue
                
                total = round(price * qty, 2)
                
                items_to_add.append({
                    'name': item_name,
                    'price': price,
                    'quantity': qty,
                    'total': total,
                    'paid': 0,
                    'balance': total,
                    'added_at': datetime.now()
                })
            except (ValueError, TypeError):
                continue
        
        # ============ PARSE PAYMENT FROM FORM ============
        payment_amount_str = request.form.get('payment_amount', '0').strip()
        try:
            payment_amount = float(payment_amount_str) if payment_amount_str else 0
            payment_amount = max(0, payment_amount)  # Ensure non-negative
        except (ValueError, TypeError):
            payment_amount = 0
        
        # ============ SCENARIO VALIDATION ============
        has_items = len(items_to_add) > 0
        has_payment = payment_amount > 0
        
        if not has_items and not has_payment:
            return jsonify({
                'success': False,
                'error': 'Please either add items or record a payment!'
            }), 400
        
        # ============ SCENARIO 1: ITEMS ONLY ============
        if has_items and not has_payment:
            # Add items to customer
            items = customer.get('items', [])
            items.extend(items_to_add)
            
            # Recalculate totals
            total_amount = sum(i.get('total', 0) for i in items)
            total_paid = customer.get('paid', 0)
            balance = round(total_amount - total_paid, 2)
            
            # Update customer
            customers_collection.update_one(
                {'_id': ObjectId(customer_id)},
                {'$set': {
                    'items': items,
                    'total': total_amount,
                    'paid': total_paid,
                    'balance': balance,
                    'last_updated': datetime.now()
                }}
            )
            
            return jsonify({
                'success': True,
                'message': f'✅ Successfully added {len(items_to_add)} item(s) to {customer["name"]}!',
                'scenario': 'items_only',
                'items_count': len(items_to_add),
                'payment_amount': 0
            }), 200
        
        # ============ SCENARIO 2: PAYMENT ONLY ============
        elif not has_items and has_payment:
            customer_items = customer.get('items', [])
            
            if not customer_items:
                return jsonify({
                    'success': False,
                    'error': 'No items to pay for! Please add items first.'
                }), 400
            
            # Calculate total balance
            total_balance = sum(i.get('balance', 0) for i in customer_items)
            
            if payment_amount > total_balance:
                return jsonify({
                    'success': False,
                    'error': f'Payment of ${payment_amount:.2f} exceeds balance of ${total_balance:.2f}!'
                }), 400
            
            # Distribute payment across items (from oldest to newest)
            remaining_payment = payment_amount
            for item in customer_items:
                if remaining_payment <= 0:
                    break
                
                item_balance = item.get('balance', 0)
                if item_balance > 0:
                    payment_for_item = min(remaining_payment, item_balance)
                    item['paid'] = round(item.get('paid', 0) + payment_for_item, 2)
                    item['balance'] = round(item['total'] - item['paid'], 2)
                    remaining_payment -= payment_for_item
            
            # Recalculate customer totals
            total_amount = sum(i['total'] for i in customer_items)
            total_paid = sum(i['paid'] for i in customer_items)
            balance = round(total_amount - total_paid, 2)
            
            # Add to payment history
            payment_history = customer.get('payment_history', [])
            payment_history.append({
                'amount': payment_amount,
                'date': datetime.now(),
                'type': 'general_payment',
                'notes': 'Payment recorded'
            })
            
            # Update customer
            customers_collection.update_one(
                {'_id': ObjectId(customer_id)},
                {'$set': {
                    'items': customer_items,
                    'payment_history': payment_history,
                    'total': total_amount,
                    'paid': total_paid,
                    'balance': balance,
                    'last_updated': datetime.now()
                }}
            )
            
            return jsonify({
                'success': True,
                'message': f'💰 Payment of ${payment_amount:.2f} recorded successfully!',
                'scenario': 'payment_only',
                'items_count': 0,
                'payment_amount': payment_amount,
                'remaining_balance': balance
            }), 200
        
        # ============ SCENARIO 3: ITEMS AND PAYMENT ============
        else:
            # Add items to customer
            items = customer.get('items', [])
            items.extend(items_to_add)
            
            # Calculate new total before payment
            total_amount = sum(i.get('total', 0) for i in items)
            
            # Calculate balance needed for new items
            new_items_total = sum(i.get('total', 0) for i in items_to_add)
            
            # Apply payment (from oldest to newest)
            remaining_payment = payment_amount
            for item in items:
                if remaining_payment <= 0:
                    break
                
                item_balance = item.get('balance', 0)
                if item_balance > 0:
                    payment_for_item = min(remaining_payment, item_balance)
                    item['paid'] = round(item.get('paid', 0) + payment_for_item, 2)
                    item['balance'] = round(item['total'] - item['paid'], 2)
                    remaining_payment -= payment_for_item
            
            # Recalculate totals
            total_paid = sum(i['paid'] for i in items)
            balance = round(total_amount - total_paid, 2)
            
            # Add to payment history
            payment_history = customer.get('payment_history', [])
            payment_history.append({
                'amount': payment_amount,
                'date': datetime.now(),
                'type': 'combined_transaction',
                'items_added': len(items_to_add),
                'notes': f'Added {len(items_to_add)} item(s) and payment received'
            })
            
            # Update customer
            customers_collection.update_one(
                {'_id': ObjectId(customer_id)},
                {'$set': {
                    'items': items,
                    'payment_history': payment_history,
                    'total': total_amount,
                    'paid': total_paid,
                    'balance': balance,
                    'last_updated': datetime.now()
                }}
            )
            
            return jsonify({
                'success': True,
                'message': f'✅ Added {len(items_to_add)} item(s) and recorded ${payment_amount:.2f} payment!',
                'scenario': 'items_and_payment',
                'items_count': len(items_to_add),
                'payment_amount': payment_amount,
                'remaining_balance': balance
            }), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error processing transaction: {str(e)}'
        }), 500


# ==================== ERROR HANDLERS ====================

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return render_template('error.html', error='Page not found!'), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    return render_template('error.html', error='Internal server error!'), 500


# ==================== MAIN ====================

if __name__ == '__main__':
    print("\n" + "="*50)
    print("Chemical Shop Billing System - Flask App")
    print("="*50)
    print("Starting Flask server...")
    print("Visit: http://localhost:5000")
    print("="*50 + "\n")
    
    app.run(debug=True, host='localhost', port=5000)

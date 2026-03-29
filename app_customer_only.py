"""
Flask Backend for Customer Registration (Customer Details Only)
Simplified version - only collects and saves customer information without items
"""

from flask import Flask, render_template, request, redirect, url_for
from pymongo import MongoClient
from datetime import datetime

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'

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


# ==================== ROUTES ====================

@app.route('/')
def index():
    """Home page"""
    return render_template('index.html')


@app.route('/add', methods=['GET', 'POST'])
def add_customer():
    """Add new customer - only customer details (no items)"""
    
    if request.method == 'POST':
        # Get form data
        customer_name = request.form.get('customer_name', '').strip()
        token_number = request.form.get('token_number', '').strip()
        phone_number = request.form.get('phone_number', '').strip()
        nic_number = request.form.get('nic_number', '').strip()
        address = request.form.get('address', '').strip()
        
        # Validation: Check required fields
        if not customer_name or not token_number or not phone_number:
            return render_template('add.html', 
                error='❌ Customer Name, Token Number, and Phone Number are required!')
        
        # Validation: Check if token already exists (must be unique)
        existing_token = customers_collection.find_one({'token_number': token_number})
        if existing_token:
            return render_template('add.html', 
                error=f'❌ Token Number "{token_number}" already exists! Please use a unique token.')
        
        # Validation: Check if customer name already exists (optional)
        existing_name = customers_collection.find_one({
            'name': {'$regex': f'^{customer_name}$', '$options': 'i'}
        })
        if existing_name:
            return render_template('add.html', 
                error=f'❌ Customer "{customer_name}" already exists!')
        
        try:
            # Create new customer document
            new_customer = {
                'name': customer_name,
                'token_number': token_number,
                'phone_number': phone_number,
                'nic_number': nic_number if nic_number else None,
                'address': address if address else None,
                'created_at': datetime.now(),
                'last_updated': datetime.now()
            }
            
            # Insert into MongoDB
            result = customers_collection.insert_one(new_customer)
            
            success_msg = f'✅ Customer "{customer_name}" (Token: {token_number}) created successfully!'
            return render_template('add.html', success=success_msg, customer=new_customer)
        
        except Exception as e:
            return render_template('add.html', 
                error=f'❌ Error saving customer: {str(e)}')
    
    return render_template('add.html')


@app.route('/customers', methods=['GET'])
def view_customers():
    """View all customers"""
    try:
        customers = list(customers_collection.find().sort('created_at', -1))
        return render_template('customers.html', customers=customers)
    except Exception as e:
        return render_template('error.html', 
            error=f'Error loading customers: {str(e)}'), 400


@app.route('/customer/<customer_id>', methods=['GET'])
def view_customer(customer_id):
    """View details of a specific customer"""
    from bson.objectid import ObjectId
    
    try:
        customer = customers_collection.find_one({'_id': ObjectId(customer_id)})
        if not customer:
            return render_template('error.html', error='Customer not found!'), 404
        
        return render_template('customer_detail.html', customer=customer)
    except Exception as e:
        return render_template('error.html', error=f'Error: {str(e)}'), 400


@app.route('/customer/<customer_id>/edit', methods=['GET', 'POST'])
def edit_customer(customer_id):
    """Edit customer details"""
    from bson.objectid import ObjectId
    
    try:
        customer = customers_collection.find_one({'_id': ObjectId(customer_id)})
        if not customer:
            return render_template('error.html', error='Customer not found!'), 404
        
        if request.method == 'POST':
            # Get updated data
            customer_name = request.form.get('customer_name', '').strip()
            phone_number = request.form.get('phone_number', '').strip()
            nic_number = request.form.get('nic_number', '').strip()
            address = request.form.get('address', '').strip()
            
            # Validation
            if not customer_name or not phone_number:
                return render_template('edit_customer.html', customer=customer,
                    error='Name and Phone Number are required!')
            
            # Update customer
            customers_collection.update_one(
                {'_id': ObjectId(customer_id)},
                {'$set': {
                    'name': customer_name,
                    'phone_number': phone_number,
                    'nic_number': nic_number if nic_number else None,
                    'address': address if address else None,
                    'last_updated': datetime.now()
                }}
            )
            
            # Fetch updated customer
            updated_customer = customers_collection.find_one({'_id': ObjectId(customer_id)})
            
            return render_template('edit_customer.html', customer=updated_customer,
                success=f'✅ Customer "{customer_name}" updated successfully!')
        
        return render_template('edit_customer.html', customer=customer)
    
    except Exception as e:
        return render_template('error.html', error=f'Error: {str(e)}'), 400


@app.route('/customer/<customer_id>/delete', methods=['POST'])
def delete_customer(customer_id):
    """Delete a customer"""
    from bson.objectid import ObjectId
    
    try:
        result = customers_collection.delete_one({'_id': ObjectId(customer_id)})
        
        if result.deleted_count > 0:
            return redirect(url_for('view_customers'))
        else:
            return render_template('error.html', error='Customer not found!'), 404
    
    except Exception as e:
        return render_template('error.html', error=f'Error: {str(e)}'), 400


@app.route('/api/customers', methods=['GET'])
def api_get_customers():
    """API endpoint to get all customers as JSON"""
    from flask import jsonify
    
    try:
        customers = list(customers_collection.find())
        
        # Convert ObjectId to string for JSON serialization
        for customer in customers:
            customer['_id'] = str(customer['_id'])
        
        return jsonify(customers)
    except Exception as e:
        return jsonify({'error': str(e)}), 400


@app.route('/api/customer/<token>', methods=['GET'])
def api_get_customer_by_token(token):
    """API endpoint to get customer by token number"""
    from flask import jsonify
    
    try:
        customer = customers_collection.find_one({'token_number': token})
        
        if not customer:
            return jsonify({'error': 'Customer not found'}), 404
        
        customer['_id'] = str(customer['_id'])
        return jsonify(customer)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 400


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
    print("Chemical Shop - Customer Management System")
    print("="*50)
    print("Starting Flask server...")
    print("Visit: http://localhost:5000")
    print("="*50 + "\n")
    
    app.run(debug=True, host='localhost', port=5000)

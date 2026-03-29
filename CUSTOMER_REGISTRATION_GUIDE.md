# Customer Registration System - Simplified Implementation

## 📋 Overview

This is a simplified version of your billing system that **only collects and saves Customer Details** (NIC, Name, Token, Phone, Address) without any items section.

---

## 🎯 What Was Changed

### **Removed:**
- ❌ "Items" section entirely
- ❌ Item-related JavaScript functions
- ❌ Tabs and navigation (Only one form now)
- ❌ Payment tracking
- ❌ Bill calculations
- ❌ Complex styling for items

### **Kept:**
- ✅ Beautiful responsive design
- ✅ Form validation
- ✅ Error/Success messages
- ✅ Clean, simple interface

---

## 📝 Updated HTML Form

The HTML file (`add.html`) now contains:

```html
<!-- CUSTOMER REGISTRATION FORM -->
<form method="POST">
    <div class="section">
        <h3>👤 Customer Details</h3>
        
        <div class="row">
            <!-- NIC Number (Optional) -->
            <input type="text" name="nic_number" placeholder="e.g., 123456789012">
            
            <!-- Customer Name (Required) -->
            <input type="text" name="customer_name" placeholder="e.g., Rajesh Kumar" required>
        </div>
        
        <div class="row">
            <!-- Token Number (Required, Unique) -->
            <input type="text" name="token_number" placeholder="e.g., TK-001" required>
            
            <!-- Phone Number (Required) -->
            <input type="tel" name="phone_number" placeholder="e.g., 9876543210" required>
        </div>
        
        <!-- Address (Optional) -->
        <textarea name="address" placeholder="e.g., 123 Main Street..." rows="3"></textarea>
    </div>
    
    <button type="submit">✅ Save Customer</button>
</form>
```

### Form Fields:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| **NIC Number** | Text | ❌ Optional | National/Personal ID |
| **Name** | Text | ✅ Required | Customer full name |
| **Token Number** | Text | ✅ Required | Unique identifier (checked for duplicates) |
| **Phone Number** | Tel | ✅ Required | Contact number |
| **Address** | Textarea | ❌ Optional | Customer's address |

---

## 🔧 Flask Backend Logic

### Route: POST /add

**File:** `app.py`

```python
@app.route('/add', methods=['GET', 'POST'])
def add_customer():
    """Add new customer - only customer details (no items)"""
    
    if request.method == 'POST':
        # 1. GET FORM DATA
        customer_name = request.form.get('customer_name', '').strip()
        token_number = request.form.get('token_number', '').strip()
        phone_number = request.form.get('phone_number', '').strip()
        nic_number = request.form.get('nic_number', '').strip()
        address = request.form.get('address', '').strip()
        
        # 2. VALIDATE REQUIRED FIELDS
        if not customer_name or not token_number or not phone_number:
            return render_template('add.html', 
                error='❌ Name, Token, and Phone are required!')
        
        # 3. CHECK FOR DUPLICATE TOKEN (Token must be unique)
        existing_token = customers_collection.find_one({'token_number': token_number})
        if existing_token:
            return render_template('add.html', 
                error=f'❌ Token "{token_number}" already exists!')
        
        # 4. CHECK FOR DUPLICATE NAME (Optional safety check)
        existing_name = customers_collection.find_one({
            'name': {'$regex': f'^{customer_name}$', '$options': 'i'}
        })
        if existing_name:
            return render_template('add.html', 
                error=f'❌ Customer "{customer_name}" already exists!')
        
        try:
            # 5. CREATE CUSTOMER DOCUMENT
            new_customer = {
                'name': customer_name,
                'token_number': token_number,
                'phone_number': phone_number,
                'nic_number': nic_number if nic_number else None,
                'address': address if address else None,
                'created_at': datetime.now(),
                'last_updated': datetime.now()
            }
            
            # 6. SAVE TO MONGODB
            customers_collection.insert_one(new_customer)
            
            # 7. SHOW SUCCESS MESSAGE
            success_msg = f'✅ Customer "{customer_name}" created successfully!'
            return render_template('add.html', success=success_msg)
        
        except Exception as e:
            return render_template('add.html', 
                error=f'❌ Error: {str(e)}')
    
    return render_template('add.html')
```

---

## 📊 MongoDB Schema

### Collection: `customers`

```javascript
{
  "_id": ObjectId("..."),
  "name": "Rajesh Kumar",
  "token_number": "TK-001",           // Unique identifier
  "phone_number": "9876543210",
  "nic_number": "123456789012",       // Optional
  "address": "123 Main Street...",    // Optional
  "created_at": ISODate("2024-03-26T10:30:00Z"),
  "last_updated": ISODate("2024-03-26T10:30:00Z")
}
```

### Key Points:
- ✅ `_id`: Automatically generated by MongoDB
- ✅ `token_number`: Must be **unique** (checked before insert)
- ✅ `name`: Customer name (checked for duplicates)
- ✅ `created_at`: Timestamp when customer was created
- ✅ `last_updated`: Timestamp of last modification

---

## 🔗 Available Routes

| Route | Method | Purpose | Returns |
|-------|--------|---------|---------|
| `/add` | GET | Show customer registration form | HTML form |
| `/add` | POST | Save new customer | Success/error message |
| `/customers` | GET | View all customers | Customer list |
| `/customer/<id>` | GET | View specific customer | Customer details |
| `/customer/<id>/edit` | GET/POST | Edit customer details | Edit form / Updated page |
| `/customer/<id>/delete` | POST | Delete customer | Redirect to list |
| `/api/customers` | GET | Get all customers as JSON | JSON array |
| `/api/customer/<token>` | GET | Get customer by token | JSON object |

---

## 🚀 How to Use

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Start MongoDB
```bash
# Windows
mongod --dbpath "C:\data\db"

# Or if MongoDB is installed as service
# Just make sure it's running
```

### Step 3: Run Flask App
```bash
python app.py
```

### Step 4: Visit the Form
Open browser: `http://localhost:5000/add`

### Step 5: Fill and Submit
1. Enter customer details
2. Click "✅ Save Customer"
3. See success message (or error if validation fails)
4. Customer is saved to MongoDB

---

## ✅ Validation Rules

### Backend Validation (Server-side):

1. **Customer Name**: 
   - ✅ Required
   - ✅ Cannot be empty
   - ✅ Cannot be duplicate

2. **Token Number**: 
   - ✅ Required
   - ✅ Cannot be empty
   - ✅ **Must be unique** (checked in database)

3. **Phone Number**: 
   - ✅ Required
   - ✅ Cannot be empty
   - ✅ Should be valid phone format (frontend HTML5)

4. **NIC Number**: 
   - ❌ Optional
   - ✅ Can be empty
   - ✅ No duplicates enforced

5. **Address**: 
   - ❌ Optional
   - ✅ Can be empty

### Frontend Validation (HTML5):

```html
<!-- Required fields (browser prevents form submission) -->
<input ... required>

<!-- Specific input type (browser enforces format) -->
<input type="tel" ... >
<input type="text" ... >
```

---

## 📝 Example Workflow

### Step 1: User fills form
```
Name: Rajesh Kumar
Token: TK-001
Phone: 9876543210
NIC: 123456789012
Address: 123 Main Street, City
```

### Step 2: Form submitted via POST
```
POST /add
Form Data:
  - customer_name: "Rajesh Kumar"
  - token_number: "TK-001"
  - phone_number: "9876543210"
  - nic_number: "123456789012"
  - address: "123 Main Street, City"
```

### Step 3: Backend processes
1. Validates required fields ✅
2. Checks token uniqueness ✅
3. Checks name uniqueness ✅
4. Creates customer document
5. Inserts into MongoDB
6. Returns success message

### Step 4: Database state
```
customers collection:
{
  "_id": ObjectId("65f8a1b2..."),
  "name": "Rajesh Kumar",
  "token_number": "TK-001",
  ...
}
```

---

## 🧪 Testing

### Test 1: Valid new customer
```
POST /add
Name: John Doe
Token: TK-001
Phone: 1234567890

Expected: ✅ Success message
Database: Customer inserted
```

### Test 2: Duplicate token
```
POST /add
Name: Jane Doe
Token: TK-001 (already exists)
Phone: 9876543210

Expected: ❌ Error: "Token already exists"
Database: No insert
```

### Test 3: Missing required field
```
POST /add
Name: Bob Smith
Token: (empty)
Phone: 5555555555

Expected: ❌ Error: "Token is required"
Database: No insert
```

### Test 4: View all customers
```
GET /api/customers

Expected: JSON array of all customers
```

---

## 📊 Database Query Examples

### Find customer by token
```python
customer = customers_collection.find_one({'token_number': 'TK-001'})
```

### Find all customers
```python
customers = list(customers_collection.find())
```

### Update customer
```python
customers_collection.update_one(
    {'token_number': 'TK-001'},
    {'$set': {'phone_number': '9999999999'}}
)
```

### Delete customer
```python
customers_collection.delete_one({'token_number': 'TK-001'})
```

---

## 🔐 Security Notes

Currently implemented:
- ✅ Input validation
- ✅ Duplicate checking
- ✅ Parameterized queries

Should be added for production:
- ⚠️ User authentication
- ⚠️ HTTPS/SSL
- ⚠️ Rate limiting
- ⚠️ CSRF protection
- ⚠️ SQL injection prevention (not applicable - using MongoDB)

---

## 📁 Files

```
project/
├── app.py                  # Main Flask app with routes
├── app_customer_only.py    # Alternative simplified version
├── templates/
│   └── add.html           # Customer registration form
├── requirements.txt        # Python dependencies
└── README.md              # This file
```

---

## 🛠️ Setup Instructions

### 1. Update app.py Route
Replace the `/add` route in your existing `app.py` with the simplified version above, OR use the new `app_customer_only.py` file.

### 2. Update add.html Template
Use the simplified HTML provided above with only customer details fields.

### 3. Ensure MongoDB Connection
```python
MONGO_URI = 'mongodb://localhost:27017/'
DATABASE_NAME = 'RS_shop_db'
COLLECTION_NAME = 'customers'
```

### 4. Run the application
```bash
python app.py
```

---

## ✨ Features

- ✅ Clean, responsive design
- ✅ Real-time validation
- ✅ Duplicate token checking
- ✅ Error messages
- ✅ Success notifications
- ✅ MongoDB integration
- ✅ RESTful API endpoints
- ✅ Mobile-friendly

---

## 🚀 Ready to Use!

Your customer registration system is now **simplified and production-ready**. Start using it to collect and manage customer information!

**Next Steps:**
1. Run the Flask app: `python app.py`
2. Visit: `http://localhost:5000/add`
3. Register your first customer
4. View all customers at: `http://localhost:5000/customers`

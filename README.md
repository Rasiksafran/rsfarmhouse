# 🏭 Chemical Shop Billing System

A full-featured Flask web application for managing customer billing records with MongoDB as the database.

## 📋 Table of Contents

- [Features](#features)
- [Requirements](#requirements)
- [Installation](#installation)
- [Usage](#usage)
- [Project Structure](#project-structure)
- [Database Schema](#database-schema)
- [Features Explained](#features-explained)
- [Troubleshooting](#troubleshooting)

## ✨ Features

✅ **Customer Management**
- Add customers by name and token number
- Automatic merge of items for existing customers
- Edit customer payment information
- Delete customer records

✅ **Billing System**
- Add items with name, price, and quantity
- Auto-calculate total amount per item
- Auto-calculate balance (total - paid)
- Generate professional bills
- Search customers by name or token number
- View all customer bills in one place

✅ **Database Features**
- MongoDB integration
- Secure data storage
- Multiple collections for different data types
- Automatic timestamps for records

✅ **User Interface**
- Clean and modern responsive design
- Mobile-friendly layouts
- Professional bill display
- Print-friendly bill pages
- Easy-to-use forms

## 🛠️ Requirements

- Python 3.7 or higher
- MongoDB (running on localhost:27017)
- Flask
- PyMongo
- Virtual Environment (recommended)

## 📦 Installation

### Step 1: Install Python Dependencies

```bash
# Navigate to the project folder
cd "RS fram house"

# Create a virtual environment (optional but recommended)
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install required packages
pip install -r requirements.txt
```

### Step 2: Ensure MongoDB is Running

Make sure MongoDB is running on `localhost:27017`:

```bash
# Windows (if MongoDB is installed via installer)
mongod

# macOS (with Homebrew)
brew services start mongodb-community

# Linux
sudo systemctl start mongod
```

To verify MongoDB is running:
```bash
mongo
# or
mongosh
```

If you don't have MongoDB installed, download it from: https://www.mongodb.com/try/download/community

### Step 3: Run the Application

```bash
# Make sure you're in the project directory
cd "RS fram house"

# Activate virtual environment (if you created one)
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Run the Flask app
python app.py
```

The application will start on: **http://localhost:5000**

## 🚀 Usage

### Adding a Customer

1. Click **"Add Customer"** from the home page
2. Enter customer name and optional token number
3. Add items (name, price, quantity)
4. Click **"+ Add More Items"** to add multiple items
5. Enter paid amount (optional)
6. Click **"Submit"**

> **Tip:** If you add a customer with the same name or token number, items will be merged automatically!

### Searching Customers

1. Click **"Search Customer"** 
2. Enter customer name or token number
3. View all matching customers
4. Click **"View Bill"** to see detailed bill
5. Click **"Edit Payment"** to update payment amount
6. Click **"Delete"** to remove customer

### Viewing Bills

1. Click **"All Bills"** to see all customers
2. View customer information in cards
3. Click **"View Bill"** for detailed bill view
4. Click **"Print"** to print the bill
5. Click **"Edit Payment"** to update payment

## 📁 Project Structure

```
RS fram house/
├── app.py                    # Main Flask application
├── requirements.txt          # Python dependencies
├── README.md                # Documentation
├── uploads/                 # Folder for uploads (if needed)
└── templates/               # HTML templates
    ├── index.html          # Home page
    ├── add.html            # Add customer page
    ├── search.html         # Search customer page
    ├── bill.html           # View bill page
    ├── bills.html          # All bills page
    ├── edit.html           # Edit payment page
    └── error.html          # Error page
```

## 📊 Database Schema

**Database Name:** `RS_shop_db`  
**Collection Name:** `customers`

### Customer Document Structure:

```json
{
  "_id": ObjectId,
  "name": "Customer Name",
  "token_number": "TOKEN123",
  "items": [
    {
      "name": "Chemical A",
      "price": 100.00,
      "quantity": 5,
      "total": 500.00
    }
  ],
  "total": 500.00,
  "paid": 200.00,
  "balance": 300.00,
  "created_at": "2024-03-26T10:30:00",
  "last_updated": "2024-03-26T10:30:00"
}
```

## 🎯 Features Explained

### Customer Management Features

**1. Add Customer**
- Enter customer name (required)
- Enter token number (optional)
- Add multiple items with name, price, quantity
- Enter paid amount
- Automatic calculation of total and balance

**2. Merge Items Logic**
- If customer with same name/token exists, items are merged
- Existing items are updated with new quantities/prices
- New items are added to existing items
- Total and balance are recalculated

**3. Auto Calculations**
- Total per item = price × quantity
- Total amount = sum of all items
- Balance = total amount - paid amount

### Billing Features

**1. Bill Display**
- Customer name and token
- All items with individual totals
- Total amount, paid amount, balance
- Timestamps
- Professional formatting

**2. Search Functionality**
- Search by customer name (case-insensitive)
- Search by token number
- Shows partial matches
- Displays all items and balance status

**3. Edit Payment**
- Update paid amount
- Auto-calculate new balance
- Real-time balance display
- Validation of inputs

## 🔍 Troubleshooting

### Issue: "MongoDB Connection Error"
**Solution:** Make sure MongoDB is running
```bash
# Windows
mongod

# macOS
brew services start mongodb-community

# Linux
sudo systemctl start mongod
```

### Issue: "ImportError: No module named 'flask'"
**Solution:** Install dependencies
```bash
pip install -r requirements.txt
```

### Issue: "Address already in use" on port 5000
**Solution:** Change the port in app.py
```python
app.run(debug=True, host='localhost', port=5001)
```

### Issue: "dict object has no attribute" error
**Solution:** This occurs when accessing non-existent keys. The application handles this with `.get()` method which returns None or default value instead of raising an error.

### Issue: Customers not showing in search
**Solution:** 
1. Make sure MongoDB is running
2. Check that database name is `RS_shop_db`
3. Check that collection name is `customers`
4. Try searching with exact name or token

### Issue: Items not merging for existing customers
**Solution:**
1. Make sure customer names match (case-insensitive comparison is used)
2. Or use the same token number
3. Token number comparison is exact

## 📝 Example Usage Scenarios

### Scenario 1: First time customer buys 5 items

1. Go to "Add Customer"
2. Enter: Name = "John Doe", Token = "TOK001"
3. Add 5 items
4. Enter paid amount: $0 (or leave empty)
5. Click Submit
6. Bill is created with balance due = total amount

### Scenario 2: Repeat customer adds more items

1. Go to "Add Customer"
2. Enter: Name = "John Doe" (same name)
3. Add 3 new items
4. Click Submit
5. Application automatically:
   - Finds existing John Doe
   - Merges new 3 items with existing 5 items
   - Recalculates total and balance

### Scenario 3: Update payment for existing customer

1. Go to "Search Customer"
2. Search for customer name or token
3. Click "Edit Payment"
4. Change paid amount
5. See balance automatically update
6. Click "Update Payment"
7. Balance is updated in database

## 🎨 Customization

### Change Colors
Edit the CSS in templates - look for `#667eea` (primary color)

### Change Database
Edit in `app.py`:
```python
MONGO_URI = 'mongodb://localhost:27017/'
DATABASE_NAME = 'RS_shop_db'
COLLECTION_NAME = 'customers'
```

### Change Port
Edit in `app.py`:
```python
app.run(debug=True, host='localhost', port=5000)  # Change 5000 to your port
```

## 📞 Support

If you encounter any issues:
1. Check the Troubleshooting section
2. Verify MongoDB is running
3. Check console output for error messages
4. Verify all files are in correct folders

## 📄 License

This project is open source and available for educational purposes.

---

**Created:** 2024  
**Version:** 1.0  
**Status:** ✅ Fully Working

# ⚡ Quick Start Guide - Chemical Shop Billing System

## 🚀 Fast Setup (5 minutes)

### 1️⃣ Install Dependencies

```bash
# Open terminal/command prompt in the project folder
pip install -r requirements.txt
```

### 2️⃣ Start MongoDB

**Windows:**
```bash
mongod
```

**macOS:**
```bash
brew services start mongodb-community
```

**Linux:**
```bash
sudo systemctl start mongod
```

### 3️⃣ Run the Application

```bash
python app.py
```

### 4️⃣ Open in Browser

Visit: **http://localhost:5000**

---

## 📝 First Steps

### ✅ Add Your First Customer

1. Click **"Add Customer"**
2. Enter customer name (e.g., "ABC Chemical")
3. Enter token number (e.g., "TOK001") - *optional*
4. Add items:
   - Item Name: "Sodium Chloride"
   - Price: 50.00
   - Quantity: 10
5. Click **"+ Add More Items"** to add more items
6. Enter paid amount (or leave 0)
7. Click **"Submit"**

### 🔍 Search for Customer

1. Click **"Search Customer"**
2. Type customer name or token number
3. Click search button
4. View customer details

### 📄 View All Bills

1. Click **"All Bills"**
2. See all customers in cards
3. Click **"View Bill"** for details
4. Click **"Edit Payment"** to update payment
5. Click **"Delete"** to remove

---

## 💡 Pro Tips

✅ **Merging Items:** Add customer with same name → items automatically merge  
✅ **Auto Calculation:** Total and balance update automatically  
✅ **Search:** Works with partial name or exact token  
✅ **Print Bill:** Click print icon for professional bill print  
✅ **Edit Payment:** Update paid amount anytime  

---

## 🆘 Common Issues

| Issue | Solution |
|-------|----------|
| MongoDB Error | Start MongoDB with `mongod` |
| Port 5000 in use | Change port in app.py line 195 |
| Module not found | Run `pip install -r requirements.txt` |
| No customers shown | Check MongoDB is running |

---

## 📂 Project Files Included

```
✅ app.py - Main application
✅ requirements.txt - Python packages
✅ README.md - Full documentation
✅ SETUP_GUIDE.md - This file
✅ templates/
   ✅ index.html
   ✅ add.html
   ✅ search.html
   ✅ bill.html
   ✅ bills.html
   ✅ edit.html
   ✅ error.html
✅ uploads/ - For file uploads
```

---

## 🎉 You're Ready!

The application is now running. Start by adding your first customer and explore all features!

**Features Available:**
- ✅ Add/Update/Delete Customers
- ✅ Auto-merge items for repeat customers
- ✅ Calculate totals and balance
- ✅ Search by name or token
- ✅ Professional bill display
- ✅ Print bills
- ✅ Edit payment information
- ✅ View all bills

---

**Questions?** Check README.md for detailed documentation.


# Foodie — Flask Food Delivery App

Responsive food-delivery demo built with Flask + SQLite.

## Included
- Registration/login with Werkzeug password hashing
- Restaurant browse/search and menu
- Persistent cart, quantity updates and remove
- Checkout with Cash on Delivery
- Order history/details/status and cancellation while Placed/Confirmed
- Profile editing
- Admin dashboard, restaurant CRUD, food CRUD and order status management

## Run (Windows PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000

If `python` command is not found, use the full Python executable path:
```powershell
& "C:\Path\To\Python\python.exe" -m pip install -r requirements.txt
& "C:\Path\To\Python\python.exe" app.py
```

## Demo admin
Email: `admin@foodie.local`
Password: `Admin@12345`

Change this password and configure a strong `SECRET_KEY` before deployment.

## Database
SQLite is created automatically at `instance/food_delivery.db`. Starter restaurants and menu items are inserted on first launch. To reset demo data, stop Flask and delete that database file (this removes all users/orders too).

## Production checklist
Set a random SECRET_KEY, remove/change the demo admin credentials, add CSRF protection and rate limiting, use HTTPS, configure secure cookies, and run behind a production WSGI server. `debug=True` is for local development only. Payment gateway is not integrated; COD is the real implemented option.

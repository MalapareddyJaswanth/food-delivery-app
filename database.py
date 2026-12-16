import sqlite3
from flask import current_app, g
from werkzeug.security import generate_password_hash

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db

def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_db():
    db = get_db()
    db.executescript("""
    CREATE TABLE IF NOT EXISTS users(
      id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
      email TEXT NOT NULL UNIQUE COLLATE NOCASE, password_hash TEXT NOT NULL,
      role TEXT NOT NULL DEFAULT 'customer', phone TEXT DEFAULT '', address TEXT DEFAULT '',
      created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS restaurants(
      id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, cuisine TEXT DEFAULT 'Popular',
      description TEXT DEFAULT '', image_url TEXT DEFAULT '', rating REAL DEFAULT 4.5,
      delivery_minutes TEXT DEFAULT '25-35 min', is_active INTEGER DEFAULT 1
    );
    CREATE TABLE IF NOT EXISTS food_items(
      id INTEGER PRIMARY KEY AUTOINCREMENT, restaurant_id INTEGER NOT NULL,
      name TEXT NOT NULL, description TEXT DEFAULT '', price REAL NOT NULL,
      image_url TEXT DEFAULT '', category TEXT DEFAULT 'Main', is_available INTEGER DEFAULT 1,
      FOREIGN KEY(restaurant_id) REFERENCES restaurants(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS cart_items(
      id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
      food_item_id INTEGER NOT NULL, quantity INTEGER NOT NULL DEFAULT 1,
      UNIQUE(user_id,food_item_id),
      FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
      FOREIGN KEY(food_item_id) REFERENCES food_items(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS orders(
      id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
      total REAL NOT NULL, delivery_address TEXT NOT NULL, payment_method TEXT DEFAULT 'COD',
      status TEXT DEFAULT 'Placed', created_at TEXT DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS order_items(
      id INTEGER PRIMARY KEY AUTOINCREMENT, order_id INTEGER NOT NULL,
      food_item_id INTEGER, food_name TEXT NOT NULL, unit_price REAL NOT NULL, quantity INTEGER NOT NULL,
      FOREIGN KEY(order_id) REFERENCES orders(id) ON DELETE CASCADE,
      FOREIGN KEY(food_item_id) REFERENCES food_items(id) ON DELETE SET NULL
    );
    """)
    # Migrate the earlier authentication-only database without deleting registered users.
    user_columns = {row[1] for row in db.execute("PRAGMA table_info(users)").fetchall()}
    migrations = {
        "role": "TEXT NOT NULL DEFAULT 'customer'",
        "phone": "TEXT DEFAULT ''",
        "address": "TEXT DEFAULT ''",
        "created_at": "TEXT DEFAULT CURRENT_TIMESTAMP",
    }
    for column, definition in migrations.items():
        if column not in user_columns:
            db.execute(f"ALTER TABLE users ADD COLUMN {column} {definition}")

    if db.execute("SELECT COUNT(*) FROM restaurants").fetchone()[0] == 0:
        rows = [
          ("Spice Route","Indian","Bold spices and comforting classics.","https://images.unsplash.com/photo-1567337710282-00832b415979?auto=format&fit=crop&w=900&q=85",4.7,"25-35 min"),
          ("The Wok House","Asian","A little wok magic in every bite.","https://images.unsplash.com/photo-1512003867696-6d5ce2b8f8d4?auto=format&fit=crop&w=900&q=85",4.6,"20-30 min"),
          ("Oven & Crust","Italian","Hand-tossed pizza and oven-fresh goodness.","https://images.unsplash.com/photo-1513104890138-7c749659a591?auto=format&fit=crop&w=900&q=85",4.8,"30-40 min"),
          ("Green Bowl","Healthy","Fresh bowls and feel-good food.","https://images.unsplash.com/photo-1512621776951-a57141f2eefd?auto=format&fit=crop&w=900&q=85",4.5,"20-30 min")
        ]
        db.executemany("INSERT INTO restaurants(name,cuisine,description,image_url,rating,delivery_minutes) VALUES(?,?,?,?,?,?)", rows)
        foods = [
          (1,"Chicken Dum Biryani","Aromatic basmati rice with dum spices.",249,"https://images.unsplash.com/photo-1563379091339-03246963d96c?auto=format&fit=crop&w=800&q=85","Biryani"),
          (1,"Paneer Butter Masala","Creamy tomato gravy with soft paneer.",199,"https://images.unsplash.com/photo-1631452180519-c014fe946bc7?auto=format&fit=crop&w=800&q=85","Curry"),
          (1,"Veg Pulao","Fragrant rice with seasonal vegetables.",159,"https://images.unsplash.com/photo-1596797038530-2c107229654b?auto=format&fit=crop&w=800&q=85","Rice"),
          (2,"Chilli Garlic Noodles","Wok-tossed noodles with garlic.",189,"https://images.unsplash.com/photo-1569718212165-3a8278d5f624?auto=format&fit=crop&w=800&q=85","Noodles"),
          (2,"Crispy Veg Momos","Dumplings with a spicy dip.",139,"https://images.unsplash.com/photo-1563245619-6e6e5d7d0a0e?auto=format&fit=crop&w=800&q=85","Starter"),
          (3,"Margherita Pizza","Tomato, mozzarella and basil.",229,"https://images.unsplash.com/photo-1579751626657-72bc17010498?auto=format&fit=crop&w=800&q=85","Pizza"),
          (3,"Farmhouse Pizza","Fresh toppings on a cheesy base.",299,"https://images.unsplash.com/photo-1593560708920-61dd98c46a4e?auto=format&fit=crop&w=800&q=85","Pizza"),
          (4,"Rainbow Buddha Bowl","Greens, grains and fresh dressing.",219,"https://images.unsplash.com/photo-1512621776951-a57141f2eefd?auto=format&fit=crop&w=800&q=85","Bowl")
        ]
        db.executemany("INSERT INTO food_items(restaurant_id,name,description,price,image_url,category) VALUES(?,?,?,?,?,?)", foods)
    if not db.execute("SELECT id FROM users WHERE email='admin@foodie.local'").fetchone():
        db.execute("INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,?)",
                   ("Foodie Admin","admin@foodie.local",generate_password_hash("Admin@12345"),"admin"))
    db.commit()

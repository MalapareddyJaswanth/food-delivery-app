from database import get_db

def restaurants(search=""):
    term = f"%{search}%"
    return get_db().execute(
        "SELECT * FROM restaurants WHERE is_active=1 AND (name LIKE ? OR cuisine LIKE ?) ORDER BY rating DESC",
        (term,term)).fetchall()

def food_items(restaurant_id, search=""):
    term = f"%{search}%"
    return get_db().execute(
        "SELECT * FROM food_items WHERE restaurant_id=? AND is_available=1 AND (name LIKE ? OR category LIKE ?) ORDER BY category,name",
        (restaurant_id,term,term)).fetchall()

def cart(user_id):
    return get_db().execute("""
    SELECT ci.id,ci.quantity,f.id food_id,f.name,f.price,f.image_url,f.is_available,
           r.name restaurant_name,r.id restaurant_id
    FROM cart_items ci JOIN food_items f ON f.id=ci.food_item_id
    JOIN restaurants r ON r.id=f.restaurant_id WHERE ci.user_id=? ORDER BY ci.id DESC
    """,(user_id,)).fetchall()

def total(items):
    return sum(float(x["price"])*int(x["quantity"]) for x in items)

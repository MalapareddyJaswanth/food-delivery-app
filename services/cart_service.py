from database import get_db
from models import cart

def add(user_id, food_id, quantity=1):
    db=get_db()
    food=db.execute("SELECT id,restaurant_id,is_available FROM food_items WHERE id=?",(food_id,)).fetchone()
    if not food or not food["is_available"]:
        return False,"This item is unavailable."
    current=cart(user_id)
    if current and any(x["restaurant_id"] != food["restaurant_id"] for x in current):
        return False,"Your cart has items from another restaurant. Clear it first."
    db.execute("""INSERT INTO cart_items(user_id,food_item_id,quantity) VALUES(?,?,?)
    ON CONFLICT(user_id,food_item_id) DO UPDATE SET quantity=MIN(quantity+excluded.quantity,20)""",
    (user_id,food_id,max(1,min(int(quantity),20))))
    db.commit()
    return True,"Added to your cart."

from database import get_db
from models import cart,total

def place(user_id,address):
    db=get_db()
    items=cart(user_id)
    if not items: return None,"Your cart is empty."
    if any(not x["is_available"] for x in items): return None,"An item is unavailable."
    order_total=total(items)
    cur=db.execute("INSERT INTO orders(user_id,total,delivery_address,payment_method,status) VALUES(?,?,?,?,?)",
                   (user_id,order_total,address,"COD","Placed"))
    order_id=cur.lastrowid
    for item in items:
        db.execute("INSERT INTO order_items(order_id,food_item_id,food_name,unit_price,quantity) VALUES(?,?,?,?,?)",
                   (order_id,item["food_id"],item["name"],item["price"],item["quantity"]))
    db.execute("DELETE FROM cart_items WHERE user_id=?",(user_id,))
    db.commit()
    return order_id,None

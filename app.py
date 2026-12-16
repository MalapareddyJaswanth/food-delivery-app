from flask import Flask, render_template, request, redirect, url_for, flash, session, g
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from config import Config
from database import get_db, init_db, close_db
from models import restaurants, food_items, cart, total
from services.cart_service import add as add_to_cart
from services.order_service import place as place_order

app=Flask(__name__)
app.config.from_object(Config)
app.teardown_appcontext(close_db)

def login_required(fn):
    @wraps(fn)
    def wrapped(*args,**kwargs):
        if not session.get("user_id"):
            flash("Please log in to continue.","info")
            return redirect(url_for("login",next=request.path))
        return fn(*args,**kwargs)
    return wrapped

def admin_required(fn):
    @wraps(fn)
    def wrapped(*args,**kwargs):
        if not session.get("user_id"):
            flash("Please log in first.","info")
            return redirect(url_for("login"))
        if session.get("user_role")!="admin":
            flash("Admin access is required.","error")
            return redirect(url_for("home"))
        return fn(*args,**kwargs)
    return wrapped

@app.context_processor
def inject_cart_count():
    count=0
    if session.get("user_id"):
        row=get_db().execute("SELECT COALESCE(SUM(quantity),0) FROM cart_items WHERE user_id=?",(session["user_id"],)).fetchone()
        count=row[0]
    return {"cart_count":count}

@app.route("/")
def home():
    q=request.args.get("q","").strip()
    return render_template("index.html",restaurants=restaurants(q),featured=restaurants()[:3],search=q)

@app.route("/register",methods=["GET","POST"])
def register():
    if session.get("user_id"): return redirect(url_for("dashboard"))
    if request.method=="POST":
        name=request.form.get("name","").strip()
        email=request.form.get("email","").strip().lower()
        password=request.form.get("password","")
        confirm=request.form.get("confirm_password","")
        db=get_db()
        if len(name)<2: flash("Please enter your full name.","error")
        elif "@" not in email or "." not in email: flash("Enter a valid email address.","error")
        elif len(password)<8: flash("Password must be at least 8 characters.","error")
        elif password!=confirm: flash("Passwords do not match.","error")
        elif db.execute("SELECT id FROM users WHERE email=? COLLATE NOCASE",(email,)).fetchone(): flash("This email is already registered.","error")
        else:
            cur=db.execute("INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,?)",
                           (name,email,generate_password_hash(password),"customer"))
            db.commit()
            session.clear(); session.update(user_id=cur.lastrowid,user_name=name,user_email=email,user_role="customer")
            flash("Your account is ready. Welcome to Foodie!","success")
            return redirect(url_for("dashboard"))
    return render_template("register.html")

@app.route("/login",methods=["GET","POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("admin_dashboard") if session.get("user_role")=="admin" else url_for("dashboard"))
    if request.method=="POST":
        email=request.form.get("email","").strip().lower()
        user=get_db().execute("SELECT * FROM users WHERE email=? COLLATE NOCASE",(email,)).fetchone()
        if not user or not check_password_hash(user["password_hash"],request.form.get("password","")):
            flash("Email or password is incorrect.","error")
        else:
            session.clear(); session.update(user_id=user["id"],user_name=user["name"],user_email=user["email"],user_role=user["role"])
            flash("Welcome back!","success")
            if user["role"]=="admin": return redirect(url_for("admin_dashboard"))
            next_url=request.args.get("next","")
            return redirect(next_url if next_url.startswith("/") and not next_url.startswith("//") else url_for("dashboard"))
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear(); flash("You have been logged out.","info")
    return redirect(url_for("home"))

@app.route("/dashboard")
@login_required
def dashboard():
    user=get_db().execute("SELECT * FROM users WHERE id=?",(session["user_id"],)).fetchone()
    recent=get_db().execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 3",(user["id"],)).fetchall()
    return render_template("dashboard.html",user=user,recent=recent)

@app.route("/restaurants")
def restaurant_list():
    q=request.args.get("q","").strip()
    return render_template("restaurants.html",restaurants=restaurants(q),search=q)

@app.route("/restaurant/<int:rid>")
def restaurant_detail(rid):
    db=get_db()
    restaurant=db.execute("SELECT * FROM restaurants WHERE id=? AND is_active=1",(rid,)).fetchone()
    if not restaurant:
        flash("Restaurant not found.","error"); return redirect(url_for("restaurant_list"))
    q=request.args.get("q","").strip()
    return render_template("restaurant_detail.html",restaurant=restaurant,items=food_items(rid,q),search=q)

@app.route("/cart")
@login_required
def view_cart():
    items=cart(session["user_id"])
    return render_template("cart.html",items=items,total=total(items))

@app.route("/cart/add/<int:food_id>",methods=["POST"])
@login_required
def cart_add(food_id):
    try: qty=int(request.form.get("quantity",1))
    except ValueError: qty=1
    ok,msg=add_to_cart(session["user_id"],food_id,qty)
    flash(msg,"success" if ok else "error")
    return redirect(request.referrer or url_for("restaurant_list"))

@app.route("/cart/update/<int:item_id>",methods=["POST"])
@login_required
def cart_update(item_id):
    try: qty=int(request.form.get("quantity",1))
    except ValueError: qty=1
    db=get_db()
    if qty<=0: db.execute("DELETE FROM cart_items WHERE id=? AND user_id=?",(item_id,session["user_id"]))
    else: db.execute("UPDATE cart_items SET quantity=? WHERE id=? AND user_id=?",(min(qty,20),item_id,session["user_id"]))
    db.commit(); flash("Cart updated.","success")
    return redirect(url_for("view_cart"))

@app.route("/cart/remove/<int:item_id>",methods=["POST"])
@login_required
def cart_remove(item_id):
    db=get_db(); db.execute("DELETE FROM cart_items WHERE id=? AND user_id=?",(item_id,session["user_id"])); db.commit()
    flash("Item removed.","info"); return redirect(url_for("view_cart"))

@app.route("/cart/clear",methods=["POST"])
@login_required
def cart_clear():
    db=get_db(); db.execute("DELETE FROM cart_items WHERE user_id=?",(session["user_id"],)); db.commit()
    flash("Cart cleared.","info"); return redirect(url_for("view_cart"))

@app.route("/checkout",methods=["GET","POST"])
@login_required
def checkout():
    db=get_db(); items=cart(session["user_id"])
    user=db.execute("SELECT * FROM users WHERE id=?",(session["user_id"],)).fetchone()
    if not items:
        flash("Your cart is empty.","info"); return redirect(url_for("view_cart"))
    if request.method=="POST":
        address=request.form.get("address","").strip()
        if len(address)<10: flash("Please enter a complete delivery address.","error")
        else:
            oid,error=place_order(session["user_id"],address)
            if error: flash(error,"error"); return redirect(url_for("view_cart"))
            return redirect(url_for("order_success",order_id=oid))
    return render_template("checkout.html",items=items,total=total(items),user=user)

@app.route("/order-success/<int:order_id>")
@login_required
def order_success(order_id):
    order=get_db().execute("SELECT * FROM orders WHERE id=? AND user_id=?",(order_id,session["user_id"])).fetchone()
    if not order: flash("Order not found.","error"); return redirect(url_for("my_orders"))
    return render_template("order_success.html",order=order)

@app.route("/orders")
@login_required
def my_orders():
    rows=get_db().execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC",(session["user_id"],)).fetchall()
    return render_template("my_orders.html",orders=rows)

@app.route("/orders/<int:oid>")
@login_required
def order_detail(oid):
    db=get_db()
    order=db.execute("SELECT * FROM orders WHERE id=? AND user_id=?",(oid,session["user_id"])).fetchone()
    if not order: flash("Order not found.","error"); return redirect(url_for("my_orders"))
    items=db.execute("SELECT * FROM order_items WHERE order_id=?",(oid,)).fetchall()
    return render_template("order_detail.html",order=order,items=items)

@app.route("/orders/<int:oid>/cancel",methods=["POST"])
@login_required
def cancel_order(oid):
    db=get_db()
    order=db.execute("SELECT * FROM orders WHERE id=? AND user_id=?",(oid,session["user_id"])).fetchone()
    if order and order["status"] in ("Placed","Confirmed"):
        db.execute("UPDATE orders SET status='Cancelled' WHERE id=?",(oid,)); db.commit(); flash("Order cancelled.","success")
    else: flash("This order cannot be cancelled now.","error")
    return redirect(url_for("order_detail",oid=oid))

@app.route("/profile",methods=["GET","POST"])
@login_required
def profile():
    db=get_db(); user=db.execute("SELECT * FROM users WHERE id=?",(session["user_id"],)).fetchone()
    if request.method=="POST":
        name=request.form.get("name","").strip()
        if len(name)<2: flash("Please enter your name.","error")
        else:
            db.execute("UPDATE users SET name=?,phone=?,address=? WHERE id=?",
                       (name,request.form.get("phone","").strip(),request.form.get("address","").strip(),user["id"]))
            db.commit(); session["user_name"]=name; flash("Profile saved.","success")
            return redirect(url_for("profile"))
    return render_template("profile.html",user=user)

# Admin area
@app.route("/admin")
@admin_required
def admin_dashboard():
    db=get_db()
    stats={"orders":db.execute("SELECT COUNT(*) FROM orders").fetchone()[0],
           "sales":db.execute("SELECT COALESCE(SUM(total),0) FROM orders WHERE status!='Cancelled'").fetchone()[0],
           "users":db.execute("SELECT COUNT(*) FROM users WHERE role='customer'").fetchone()[0],
           "foods":db.execute("SELECT COUNT(*) FROM food_items").fetchone()[0]}
    latest=db.execute("SELECT o.*,u.name customer_name FROM orders o JOIN users u ON u.id=o.user_id ORDER BY o.id DESC LIMIT 8").fetchall()
    return render_template("admin/dashboard.html",stats=stats,latest=latest)

@app.route("/admin/restaurants")
@admin_required
def admin_restaurants():
    rows=get_db().execute("SELECT * FROM restaurants ORDER BY id DESC").fetchall()
    return render_template("admin/restaurants.html",restaurants=rows)

@app.route("/admin/restaurants/new",methods=["GET","POST"])
@admin_required
def admin_restaurant_new():
    if request.method=="POST":
        db=get_db(); name=request.form.get("name","").strip()
        if len(name)<2: flash("Restaurant name is required.","error")
        else:
            db.execute("INSERT INTO restaurants(name,cuisine,description,image_url) VALUES(?,?,?,?)",
                       (name,request.form.get("cuisine","").strip(),request.form.get("description","").strip(),request.form.get("image_url","").strip()))
            db.commit(); flash("Restaurant added.","success"); return redirect(url_for("admin_restaurants"))
    return render_template("admin/restaurant_form.html",restaurant=None)

@app.route("/admin/restaurants/<int:rid>/edit",methods=["GET","POST"])
@admin_required
def admin_restaurant_edit(rid):
    db=get_db(); row=db.execute("SELECT * FROM restaurants WHERE id=?",(rid,)).fetchone()
    if not row: flash("Restaurant not found.","error"); return redirect(url_for("admin_restaurants"))
    if request.method=="POST":
        db.execute("UPDATE restaurants SET name=?,cuisine=?,description=?,image_url=?,is_active=? WHERE id=?",
                   (request.form.get("name","").strip(),request.form.get("cuisine","").strip(),request.form.get("description","").strip(),request.form.get("image_url","").strip(),1 if request.form.get("is_active") else 0,rid))
        db.commit(); flash("Restaurant updated.","success"); return redirect(url_for("admin_restaurants"))
    return render_template("admin/restaurant_form.html",restaurant=row)

@app.route("/admin/restaurants/<int:rid>/delete",methods=["POST"])
@admin_required
def admin_restaurant_delete(rid):
    db=get_db(); db.execute("DELETE FROM restaurants WHERE id=?",(rid,)); db.commit()
    flash("Restaurant deleted.","info"); return redirect(url_for("admin_restaurants"))

@app.route("/admin/food")
@admin_required
def admin_food():
    rows=get_db().execute("SELECT f.*,r.name restaurant_name FROM food_items f JOIN restaurants r ON r.id=f.restaurant_id ORDER BY f.id DESC").fetchall()
    return render_template("admin/food_items.html",items=rows)

@app.route("/admin/food/new",methods=["GET","POST"])
@admin_required
def admin_food_new():
    db=get_db(); rest=db.execute("SELECT id,name FROM restaurants ORDER BY name").fetchall()
    if request.method=="POST":
        try: price=float(request.form.get("price",0)); rid=int(request.form.get("restaurant_id",0))
        except ValueError: price=-1; rid=0
        name=request.form.get("name","").strip()
        if len(name)<2 or price<0 or not db.execute("SELECT id FROM restaurants WHERE id=?",(rid,)).fetchone(): flash("Enter valid food details.","error")
        else:
            db.execute("INSERT INTO food_items(restaurant_id,name,description,price,image_url,category) VALUES(?,?,?,?,?,?)",
                       (rid,name,request.form.get("description","").strip(),price,request.form.get("image_url","").strip(),request.form.get("category","Main").strip()))
            db.commit(); flash("Food item added.","success"); return redirect(url_for("admin_food"))
    return render_template("admin/food_form.html",item=None,restaurants=rest)

@app.route("/admin/food/<int:fid>/edit",methods=["GET","POST"])
@admin_required
def admin_food_edit(fid):
    db=get_db(); item=db.execute("SELECT * FROM food_items WHERE id=?",(fid,)).fetchone()
    rest=db.execute("SELECT id,name FROM restaurants ORDER BY name").fetchall()
    if not item: flash("Food item not found.","error"); return redirect(url_for("admin_food"))
    if request.method=="POST":
        try: price=float(request.form.get("price",0)); rid=int(request.form.get("restaurant_id",0))
        except ValueError: price=-1; rid=0
        if price<0: flash("Enter a valid price.","error")
        else:
            db.execute("UPDATE food_items SET restaurant_id=?,name=?,description=?,price=?,image_url=?,category=?,is_available=? WHERE id=?",
                       (rid,request.form.get("name","").strip(),request.form.get("description","").strip(),price,request.form.get("image_url","").strip(),request.form.get("category","Main").strip(),1 if request.form.get("is_available") else 0,fid))
            db.commit(); flash("Food item updated.","success"); return redirect(url_for("admin_food"))
    return render_template("admin/food_form.html",item=item,restaurants=rest)

@app.route("/admin/food/<int:fid>/delete",methods=["POST"])
@admin_required
def admin_food_delete(fid):
    db=get_db(); db.execute("DELETE FROM food_items WHERE id=?",(fid,)); db.commit()
    flash("Food item deleted.","info"); return redirect(url_for("admin_food"))

@app.route("/admin/orders")
@admin_required
def admin_orders():
    rows=get_db().execute("SELECT o.*,u.name customer_name,u.email customer_email FROM orders o JOIN users u ON u.id=o.user_id ORDER BY o.id DESC").fetchall()
    return render_template("admin/orders.html",orders=rows)

@app.route("/admin/orders/<int:oid>/status",methods=["POST"])
@admin_required
def admin_order_status(oid):
    status=request.form.get("status","")
    allowed={"Placed","Confirmed","Preparing","Out for Delivery","Delivered","Cancelled"}
    if status not in allowed: flash("Invalid status.","error")
    else:
        db=get_db(); db.execute("UPDATE orders SET status=? WHERE id=?",(status,oid)); db.commit(); flash("Order status updated.","success")
    return redirect(url_for("admin_orders"))

@app.errorhandler(404)
def not_found(error): return render_template("404.html"),404

@app.errorhandler(500)
def server_error(error): return render_template("500.html"),500

with app.app_context():
    init_db()

if __name__=="__main__":
    app.run(debug=True)

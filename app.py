import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash
from models import db, User, Item, ReturnRequest, Notification
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-key")

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///lost_found.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

with app.app_context():
    db.create_all()
# ADMIN ACCESS PROTECTION
def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):

        if "user_id" not in session:
            return redirect(url_for("login"))

        user = db.session.get(User, session["user_id"])

        if not user or user.role != "admin":
            return "Access Denied! Admin Only.", 403

        return view(*args, **kwargs)

    return wrapped    


# HOME
@app.route("/")
def home():
    return render_template("index.html")


# DASHBOARD
@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect(url_for("login"))

    user = db.session.get(User, session["user_id"])

    if not user:
        session.clear()
        return redirect(url_for("login"))

    total_items = Item.query.filter_by(user_id=user.id).count()

    active_items = Item.query.filter_by(
        user_id=user.id,
        status="active"
    ).count()

    returned_items = Item.query.filter_by(
        user_id=user.id,
        status="returned"
    ).count()

    unread_notifications = Notification.query.filter_by(
        user_id=user.id,
        is_read=False
    ).count()

    return render_template(
        "dashboard.html",
        username=user.username,
        total_items=total_items,
        active_items=active_items,
        returned_items=returned_items,
        unread_notifications=unread_notifications,
        is_admin=(user.role == "admin")
    )

# ADMIN DASHBOARD
@app.route("/admin")
@admin_required
def admin_dashboard():

    total_users = User.query.count()
    total_items = Item.query.count()

    lost_items = Item.query.filter_by(
        item_type="lost"
    ).count()

    found_items = Item.query.filter_by(
        item_type="found"
    ).count()

    active_items = Item.query.filter_by(
        status="active"
    ).count()

    returned_items = Item.query.filter_by(
        status="returned"
    ).count()
    pending_requests = ReturnRequest.query.filter_by(
        status="pending"
    ).count()

    accepted_requests = ReturnRequest.query.filter_by(
        status="accepted"
    ).count()

    rejected_requests = ReturnRequest.query.filter_by(
        status="rejected"
    ).count()

    users = User.query.order_by(User.id.desc()).all()

    reports = Item.query.order_by(
        Item.created_at.desc()
    ).all()
    recent_reports = Item.query.order_by(
    Item.created_at.desc()
).limit(5).all()
    recent_requests = ReturnRequest.query.order_by(
    ReturnRequest.created_at.desc()
).limit(5).all()

    return render_template(
        "admin_dashboard.html",
        total_users=total_users,
        total_items=total_items,
        lost_items=lost_items,
        found_items=found_items,
        active_items=active_items,
        returned_items=returned_items,
        pending_requests=pending_requests,
        accepted_requests=accepted_requests,
        rejected_requests=rejected_requests,
        users=users,
        reports=reports,
       recent_reports=recent_reports,
recent_requests=recent_requests
    )
# ADMIN DELETE REPORT
@app.route("/admin/delete-item/<int:item_id>", methods=["POST"])
@admin_required
def admin_delete_item(item_id):

    item = db.session.get(Item, item_id)

    if not item:
        flash("Report not found!")
        return redirect(url_for("admin_dashboard"))

    db.session.delete(item)
    db.session.commit()

    flash("Report deleted successfully!")

    return redirect(url_for("admin_dashboard"))
# CHANGE USER ROLE
@app.route("/admin/change-role/<int:user_id>", methods=["POST"])
@admin_required
def change_user_role(user_id):

    user = db.session.get(User, user_id)

    if not user:
        flash("User not found!")
        return redirect(url_for("admin_dashboard"))

    if user.id == session["user_id"]:
        flash("You cannot change your own role!")
        return redirect(url_for("admin_dashboard"))
    if user.role == "admin":

        admin_count = User.query.filter_by(role="admin").count()

        if admin_count <= 1:
            flash("At least one admin must remain!")
            return redirect(url_for("admin_dashboard"))

        user.role = "user"

    else:
        user.role = "admin"

    db.session.commit()

    flash("User role updated successfully!")

    return redirect(url_for("admin_dashboard"))
# REGISTER
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form.get("username")
        email = request.form.get("email")
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")

        if password != confirm_password:
            return render_template(
                "register.html",
                message="Passwords do not match!"
            )

        if User.query.filter_by(email=email).first():
            return render_template(
                "register.html",
                message="Email already registered!"
            )

        new_user = User(
            username=username,
            email=email,
            password=generate_password_hash(password)
        )

        db.session.add(new_user)
        db.session.commit()

        return render_template(
            "register.html",
            message="Account created successfully!"
        )

    return render_template("register.html")


# LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email")
        password = request.form.get("password")

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):

            session.clear()
            session["user_id"] = user.id

            return redirect(url_for("dashboard"))

        flash("Invalid email or password!")

    return render_template("login.html")


# REPORT ITEM
@app.route("/report-item", methods=["GET", "POST"])
def report_item():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        new_item = Item(
            title=request.form.get("title"),
            description=request.form.get("description"),
            category=request.form.get("category"),
            location=request.form.get("location"),
            item_type=request.form.get("item_type"),
            user_id=session["user_id"]
        )

        db.session.add(new_item)
        db.session.commit()

        flash("Item reported successfully!")

        return redirect(url_for("my_reports"))

    return render_template("report_item.html")


# MY REPORTS
@app.route("/my-reports")
def my_reports():

    if "user_id" not in session:
        return redirect(url_for("login"))

    reports = Item.query.filter_by(
        user_id=session["user_id"]
    ).order_by(Item.created_at.desc()).all()

    return render_template(
        "my_reports.html",
        reports=reports
    )


# BROWSE ITEMS + SEARCH + CATEGORY + LOCATION
@app.route("/browse-items")
def browse_items():

    if "user_id" not in session:
        return redirect(url_for("login"))

    query = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    location = request.args.get("location", "").strip()

    items = Item.query.filter(
        Item.status == "active",
        Item.user_id != session["user_id"]
    )

    if query:
        items = items.filter(
            Item.title.ilike(f"%{query}%")
        )

    if category:
        items = items.filter(
            Item.category == category
        )

    if location:
        items = items.filter(
            Item.location.ilike(f"%{location}%")
        )

    items = items.order_by(Item.created_at.desc()).all()

    return render_template(
        "browse_items.html",
        items=items
    )


# SEARCH ITEMS
@app.route("/search-items")
def search_items():

    if "user_id" not in session:
        return redirect(url_for("login"))

    query = request.args.get("q", "").strip()

    return redirect(
        url_for("browse_items", q=query)
    )


# EDIT ITEM
@app.route("/edit-item/<int:item_id>", methods=["GET", "POST"])
def edit_item(item_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    item = Item.query.filter_by(
        id=item_id,
        user_id=session["user_id"]
    ).first_or_404()

    if request.method == "POST":

        item.title = request.form.get("title")
        item.description = request.form.get("description")
        item.category = request.form.get("category")
        item.location = request.form.get("location")
        item.item_type = request.form.get("item_type")

        db.session.commit()

        flash("Report updated successfully!")

        return redirect(url_for("my_reports"))

    return render_template(
        "edit_item.html",
        item=item
    )


# DELETE ITEM
@app.route("/delete-item/<int:item_id>", methods=["POST"])
def delete_item(item_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    item = Item.query.filter_by(
        id=item_id,
        user_id=session["user_id"]
    ).first_or_404()

    db.session.delete(item)
    db.session.commit()

    flash("Report deleted successfully!")

    return redirect(url_for("my_reports"))


# SEND RETURN REQUEST
@app.route("/return-request/<int:item_id>", methods=["POST"])
def send_return_request(item_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    item = db.session.get(Item, item_id)

    if not item or item.status != "active":
        flash("This item is no longer available.")
        return redirect(url_for("browse_items"))

    if item.user_id == session["user_id"]:
        flash("You cannot request your own item.")
        return redirect(url_for("browse_items"))

    existing_request = ReturnRequest.query.filter_by(
        item_id=item.id,
        requester_id=session["user_id"],
        status="pending"
    ).first()

    if existing_request:
        flash("You have already sent a request for this item.")
        return redirect(url_for("browse_items"))

    message = request.form.get("message", "").strip()

    if not message:
        flash("Please enter a message.")
        return redirect(url_for("browse_items"))

    new_request = ReturnRequest(
        item_id=item.id,
        requester_id=session["user_id"],
        owner_id=item.user_id,
        message=message
    )

    db.session.add(new_request)
    db.session.flush()

    notification = Notification(
        user_id=item.user_id,
        request_id=new_request.id,
        message=f"New return request received for {item.title}."
    )

    db.session.add(notification)
    db.session.commit()

    flash("Return request sent successfully!")

    return redirect(url_for("my_requests"))


# INCOMING REQUESTS
@app.route("/incoming-requests")
def incoming_requests():

    if "user_id" not in session:
        return redirect(url_for("login"))

    requests_list = ReturnRequest.query.filter_by(
        owner_id=session["user_id"]
    ).order_by(ReturnRequest.created_at.desc()).all()

    return render_template(
        "incoming_requests.html",
        requests=requests_list
    )


# MY SENT REQUESTS
@app.route("/my-requests")
def my_requests():

    if "user_id" not in session:
        return redirect(url_for("login"))

    requests_list = ReturnRequest.query.filter_by(
        requester_id=session["user_id"]
    ).order_by(ReturnRequest.created_at.desc()).all()

    return render_template(
        "my_requests.html",
        requests=requests_list
    )


# ACCEPT / REJECT REQUEST
@app.route("/respond-request/<int:request_id>", methods=["POST"])
def respond_request(request_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    return_request = db.session.get(
        ReturnRequest,
        request_id
    )

    if not return_request:
        return "Request not found", 404

    if return_request.owner_id != session["user_id"]:
        return "Unauthorized action", 403

    if return_request.status != "pending":
        flash("This request has already been processed.")
        return redirect(url_for("incoming_requests"))

    action = request.form.get("action")

    if action == "accept":

        if return_request.item.status != "active":
            flash("This item is no longer available.")
            return redirect(url_for("incoming_requests"))

        return_request.status = "accepted"
        return_request.item.status = "returned"

        # Reject other pending requests for the same item
        other_requests = ReturnRequest.query.filter(
            ReturnRequest.item_id == return_request.item_id,
            ReturnRequest.id != return_request.id,
            ReturnRequest.status == "pending"
        ).all()

        for other in other_requests:
            other.status = "rejected"

            db.session.add(Notification(
                user_id=other.requester_id,
                request_id=other.id,
                message="Another return request was accepted for this item."
            ))

        message = "Your return request has been accepted!"

    elif action == "reject":

        return_request.status = "rejected"
        message = "Your return request was rejected."

    else:
        flash("Invalid action.")
        return redirect(url_for("incoming_requests"))

    db.session.add(Notification(
        user_id=return_request.requester_id,
        request_id=return_request.id,
        message=message
    ))

    db.session.commit()

    flash("Request updated successfully!")

    return redirect(url_for("incoming_requests"))


# NOTIFICATIONS
@app.route("/notifications")
def notifications():

    if "user_id" not in session:
        return redirect(url_for("login"))

    notification_list = Notification.query.filter_by(
        user_id=session["user_id"]
    ).order_by(Notification.created_at.desc()).all()

    return render_template(
        "notifications.html",
        notifications=notification_list
    )


# MARK NOTIFICATION AS READ
@app.route("/mark-notification-read/<int:notification_id>", methods=["POST"])
def mark_notification_read(notification_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    notification = Notification.query.filter_by(
        id=notification_id,
        user_id=session["user_id"]
    ).first_or_404()

    notification.is_read = True
    db.session.commit()

    return redirect(url_for("notifications"))


# LOGOUT
@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)
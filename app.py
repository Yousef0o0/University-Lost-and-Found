import os
import uuid
from functools import wraps
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    abort,
)
from werkzeug.utils import secure_filename
from database.init_db import init_db
from models import User, Administrator, Item, Claim

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "university-lost-and-found-secret-2026")

UPLOAD_FOLDER = os.path.join(app.root_path, "static", "uploads")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5 MB max upload

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
init_db(seed_demo_data=True)


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def save_uploaded_image(file_obj):
    if not file_obj or file_obj.filename == "":
        return None, None
    if not allowed_file(file_obj.filename):
        return None, "Invalid image format. Allowed formats: PNG, JPG, JPEG, GIF, WEBP."
    ext = secure_filename(file_obj.filename).rsplit(".", 1)[1].lower()
    unique_name = f"{uuid.uuid4().hex}.{ext}"
    file_obj.save(os.path.join(app.config["UPLOAD_FOLDER"], unique_name))
    return unique_name, None


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for("login", next=request.path))
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in as an administrator.", "warning")
            return redirect(url_for("login"))
        if session.get("role") != "admin":
            flash("Access denied. Administrator privileges are required.", "danger")
            return redirect(url_for("dashboard"))
        return f(*args, **kwargs)
    return decorated_function


@app.context_processor
def inject_globals():
    return {
        "categories": Item.CATEGORIES,
        "statuses": Item.STATUSES,
        "current_user": {
            "user_id": session.get("user_id"),
            "full_name": session.get("full_name"),
            "email": session.get("email"),
            "role": session.get("role"),
        }
        if "user_id" in session
        else None,
    }


# ==================== PUBLIC & AUTH ROUTES ====================

@app.route("/")
def home():
    recent_items = Item.search()[:6]
    stats = Administrator.get_statistics()
    return render_template("home.html", recent_items=recent_items, stats=stats)


@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("admin_dashboard" if session.get("role") == "admin" else "dashboard"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip()
        student_id = request.form.get("student_id", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not full_name or not email or not student_id or not password:
            flash("All fields are required.", "danger")
            return render_template("register.html")
        if "@" not in email or "." not in email:
            flash("Please enter a valid email address.", "danger")
            return render_template("register.html")
        if len(password) < 6:
            flash("Password must be at least 6 characters long.", "danger")
            return render_template("register.html")
        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template("register.html")

        user_id, error = User.register(full_name, email, student_id, password, role="student")
        if error:
            flash(error, "danger")
            return render_template("register.html")

        flash("Registration successful! Please log in with your credentials.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("admin_dashboard" if session.get("role") == "admin" else "dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Please enter both email and password.", "danger")
            return render_template("login.html")

        user = User.authenticate(email, password)
        if not user:
            flash("Invalid email or password.", "danger")
            return render_template("login.html")

        session["user_id"] = user["user_id"]
        session["full_name"] = user["full_name"]
        session["email"] = user["email"]
        session["role"] = user["role"]

        flash(f"Welcome back, {user['full_name']}!", "success")
        if user["role"] == "admin":
            return redirect(url_for("admin_dashboard"))
        return redirect(url_for("dashboard"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out successfully.", "info")
    return redirect(url_for("home"))


# ==================== STUDENT ROUTES ====================

@app.route("/dashboard")
@login_required
def dashboard():
    if session.get("role") == "admin":
        return redirect(url_for("admin_dashboard"))
    my_items = Item.get_by_user(session["user_id"])
    my_claims = Claim.get_by_user(session["user_id"])
    return render_template("dashboard.html", my_items=my_items, my_claims=my_claims)


@app.route("/report/lost", methods=["GET", "POST"])
@login_required
def report_lost():
    if request.method == "POST":
        return _handle_report_submission("Lost", "report_lost.html")
    return render_template("report_lost.html")


@app.route("/report/found", methods=["GET", "POST"])
@login_required
def report_found():
    if request.method == "POST":
        return _handle_report_submission("Found", "report_found.html")
    return render_template("report_found.html")


def _handle_report_submission(report_type, template_name):
    item_name = request.form.get("item_name", "").strip()
    category = request.form.get("category", "").strip()
    description = request.form.get("description", "").strip()
    location = request.form.get("location", "").strip()
    item_date = request.form.get("item_date", "").strip()
    image_file = request.files.get("image")

    if not item_name or not category or not description or not location or not item_date:
        flash("Please fill in all required fields.", "danger")
        return render_template(template_name)

    if category not in Item.CATEGORIES:
        flash("Please select a valid category.", "danger")
        return render_template(template_name)

    image_path, img_error = save_uploaded_image(image_file)
    if img_error:
        flash(img_error, "danger")
        return render_template(template_name)

    item_id = Item.create_report(
        item_name=item_name,
        category=category,
        description=description,
        location=location,
        item_date=item_date,
        report_type=report_type,
        user_id=session["user_id"],
        image_path=image_path,
    )
    flash(f"{report_type} item report submitted successfully!", "success")
    return redirect(url_for("item_detail", item_id=item_id))


@app.route("/items")
def browse_items():
    query = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    report_type = request.args.get("type", "").strip()
    status = request.args.get("status", "").strip()

    items = Item.search(query=query, category=category, report_type=report_type, status=status)
    return render_template(
        "items.html",
        items=items,
        query=query,
        selected_category=category,
        selected_type=report_type,
        selected_status=status,
    )


@app.route("/items/<int:item_id>")
def item_detail(item_id):
    item = Item.get_by_id(item_id)
    if not item:
        abort(404)
    return render_template("item_detail.html", item=item)


@app.route("/items/<int:item_id>/claim", methods=["GET", "POST"])
@login_required
def submit_claim(item_id):
    item = Item.get_by_id(item_id)
    if not item:
        abort(404)

    if item["report_type"] != "Found":
        flash("Claims can only be submitted for Found items.", "warning")
        return redirect(url_for("item_detail", item_id=item_id))

    if item["status"] in ("Returned", "Closed"):
        flash("This item is no longer available for claims.", "warning")
        return redirect(url_for("item_detail", item_id=item_id))

    if request.method == "POST":
        proof_description = request.form.get("proof_description", "").strip()
        if len(proof_description) < 10:
            flash("Please provide a detailed ownership proof (at least 10 characters).", "danger")
            return render_template("submit_claim.html", item=item)

        claim_id, error = Claim.submit(item_id, session["user_id"], proof_description)
        if error:
            flash(error, "danger")
            return render_template("submit_claim.html", item=item)

        flash("Your claim has been submitted and is pending administrator review.", "success")
        return redirect(url_for("my_claims"))

    return render_template("submit_claim.html", item=item)


@app.route("/my-claims")
@login_required
def my_claims():
    claims = Claim.get_by_user(session["user_id"])
    return render_template("my_claims.html", claims=claims)


# ==================== ADMINISTRATOR ROUTES ====================

@app.route("/admin")
@admin_required
def admin_dashboard():
    stats = Administrator.get_statistics()
    recent_items = Item.search()[:5]
    pending_claims = Claim.get_all(status_filter="Pending")[:5]
    return render_template(
        "admin/dashboard.html",
        stats=stats,
        recent_items=recent_items,
        pending_claims=pending_claims,
    )


@app.route("/admin/items")
@admin_required
def admin_manage_items():
    query = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    report_type = request.args.get("type", "").strip()
    status = request.args.get("status", "").strip()

    items = Item.search(query=query, category=category, report_type=report_type, status=status)
    return render_template(
        "admin/manage_items.html",
        items=items,
        query=query,
        selected_category=category,
        selected_type=report_type,
        selected_status=status,
    )


@app.route("/admin/items/<int:item_id>/status", methods=["POST"])
@admin_required
def admin_update_item_status(item_id):
    new_status = request.form.get("status", "").strip()
    if Item.update_status(item_id, new_status):
        flash(f"Item #{item_id} status updated to '{new_status}'.", "success")
    else:
        flash("Failed to update item status.", "danger")
    return redirect(url_for("admin_manage_items"))


@app.route("/admin/items/<int:item_id>/delete", methods=["POST"])
@admin_required
def admin_delete_item(item_id):
    if Item.delete(item_id):
        flash(f"Item #{item_id} has been deleted.", "info")
    else:
        flash("Item not found.", "danger")
    return redirect(url_for("admin_manage_items"))


@app.route("/admin/claims")
@admin_required
def admin_manage_claims():
    status_filter = request.args.get("status", "").strip()
    claims = Claim.get_all(status_filter=status_filter)
    return render_template("admin/manage_claims.html", claims=claims, selected_status=status_filter)


@app.route("/admin/claims/<int:claim_id>/review", methods=["POST"])
@admin_required
def admin_review_claim(claim_id):
    decision = request.form.get("decision", "").strip()
    admin_notes = request.form.get("admin_notes", "").strip()

    success, error = Claim.review(claim_id, decision, admin_notes)
    if success:
        flash(f"Claim #{claim_id} has been {decision.lower()}.", "success")
    else:
        flash(error or "Unable to update claim.", "danger")
    return redirect(url_for("admin_manage_claims"))


@app.errorhandler(404)
def page_not_found(e):
    return render_template("404.html"), 404


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)

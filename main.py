from flask import Flask, render_template, request, redirect, url_for, flash, abort
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager, login_user, login_required, logout_user, current_user, UserMixin
from datetime import datetime
import json

app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'qwerty)(098765'

db = SQLAlchemy(app)
migrate = Migrate(app, db)

# ----------------- Flask-Login -----------------
login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

# ----------------- Models -----------------
class User(db.Model, UserMixin):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(100), nullable=False)
    password = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), nullable=False)
    address = db.Column(db.String(200), nullable=False)
    mobile = db.Column(db.String(15), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)

class ParkingLot(db.Model):
    __tablename__ = 'Lots'
    p_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    lotname = db.Column(db.String(100), nullable=False)
    lotaddress = db.Column(db.String(500), unique=True, nullable=False)
    pincode = db.Column(db.String(10), nullable=False)
    price_per_hour = db.Column(db.Float, nullable=False, default=20.0)
    max_spots = db.Column(db.Integer, nullable=False, default=10)

class ParkingSpot(db.Model):
    __tablename__ = 'Spots'
    s_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    spotname = db.Column(db.String(100), nullable=False)
    lot_id = db.Column(db.Integer, db.ForeignKey(ParkingLot.p_id), nullable=False)
    status = db.Column(db.String(1), default='A')  # A = Available, O = Occupied
    ParkingLots = db.relationship(ParkingLot, backref='spots', lazy=True)

class Booking(db.Model):
    __tablename__ = 'bookings'
    b_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey(User.id), nullable=False)
    spot_id = db.Column(db.Integer, db.ForeignKey(ParkingSpot.s_id), nullable=False)
    booking_time = db.Column(db.DateTime, nullable=False)
    release_time = db.Column(db.DateTime, nullable=True)
    status = db.Column(db.String(20), default='Active')
    user = db.relationship(User, backref='bookings', lazy=True)
    spot = db.relationship(ParkingSpot, backref='bookings', lazy=True)

# ----------------- Load User -----------------
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ----------------- Auto Admin Creation -----------------
def create_auto_admin():
    if_exists = User.query.filter_by(is_admin=True).first()
    if not if_exists:
        admin = User(
            username='Gayathri',
            email='mvsgayathri05@gmail.com',
            password='Gaya123',
            address='Bangalore, India',
            mobile='9876543210',
            is_admin=True
        )
        db.session.add(admin)
        db.session.commit()

# ----------------- Routes -----------------
@app.route('/')
def default():
    return render_template("landing.html")

# ----------------- Login -----------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user_exist = User.query.filter_by(username=username).first()

        if user_exist:
            if user_exist.password == password:
                login_user(user_exist)
                if user_exist.is_admin:
                    return redirect(url_for('admin_dashboard', username=username))
                else:
                    return redirect(url_for('dashboard', user=username))
            else:
                return render_template("login.html", error="Incorrect password")
        else:
            return redirect('/signup')
    return render_template('login.html')

# ----------------- Signup -----------------
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'GET':
        return render_template('signup.html')
    else:
        formusername = request.form.get('username')
        formpassword = request.form.get('password')
        formemail = request.form.get('email')
        formaddress = request.form.get('address')
        formmobile = request.form.get('mobile')

        user_exists = User.query.filter_by(username=formusername).first()

        if user_exists:
            flash("❗ Username already taken", "danger")
            return redirect('/signup')
        else:
            new_user = User(
                username=formusername,
                password=formpassword,
                email=formemail,
                address=formaddress,
                mobile=formmobile
            )
            db.session.add(new_user)
            db.session.commit()
            flash("✅ User registered", "success")
            return redirect('/login')
# ----------------- User Dashboard (Available Lots)-----------------
@app.route('/dashboard/<string:user>')
@login_required
def dashboard(user):
    lots = ParkingLot.query.all()
    return render_template(
        'user_dashboard.html',
        Dashusername=user,
        jinjalots=lots,
        section='lots'
    )

# ----------------- Active Bookings -----------------
@app.route('/dashboard/<string:user>/active')
@login_required
def active_bookings(user):
    active = Booking.query.filter_by(user_id=current_user.id, status='Active').all()
    return render_template(
        'user_dashboard.html',
        Dashusername=user,
        active_bookings=active,
        section='active'
    )

# ----------------- Booking History -----------------
@app.route('/dashboard/<string:user>/history')
@login_required
def booking_history(user):
    history = Booking.query.filter_by(user_id=current_user.id, status='Vacated').all()
    return render_template(
        'user_dashboard.html',
        Dashusername=user,
        booking_history=history,
        section='history'
    )

# ----------------- Add Lot -----------------
@app.route('/lots/add', methods=['GET', 'POST'])
@login_required
def add_lot():
    if not current_user.is_admin:
        abort(403)
    if request.method == 'POST':
        formname = request.form.get('lotname')
        formaddress = request.form.get('lotaddress')
        formpincode = request.form.get('pincode')
        formprice = float(request.form.get('price_per_hour', 20))
        formmaxspots = int(request.form.get('max_spots', 10))

        existing_lot = ParkingLot.query.filter_by(lotaddress=formaddress).first()
        if existing_lot:
            flash("❌ A parking lot with this address already exists!", "danger")
            return render_template('add_lot.html')

        new_lot = ParkingLot(
            lotname=formname,
            lotaddress=formaddress,
            pincode=formpincode,
            price_per_hour=formprice,
            max_spots=formmaxspots
        )
        db.session.add(new_lot)
        db.session.commit()

        # Auto-create spots
        for i in range(formmaxspots):
            spot = ParkingSpot(spotname=f"{formname}-Spot-{i+1}", lot_id=new_lot.p_id)
            db.session.add(spot)
        db.session.commit()

        flash("✅ Parking Lot and spots added successfully!", "success")
        return redirect(url_for('admin_dashboard', username='Gayathri'))

    return render_template('add_lot.html')

# ----------------- Edit Lot -----------------
@app.route('/lots/edit/<int:lot_id>', methods=['GET', 'POST'])
@login_required
def edit_lot(lot_id):
    if not current_user.is_admin:
        abort(403)  # Restrict access for non-admins

    lot = ParkingLot.query.get_or_404(lot_id)

    if request.method == 'POST':
        lotname = request.form.get('lotname')
        lotaddress = request.form.get('lotaddress')
        pincode = request.form.get('pincode')
        price_per_hour = request.form.get('price_per_hour')

        # --- Validation ---
        if not lotname or not lotaddress or not pincode or not price_per_hour:
            flash("All fields are required!", "danger")
            return redirect(url_for('edit_lot', lot_id=lot_id))

        try:
            lot.price_per_hour = float(price_per_hour)
        except ValueError:
            flash("Price per hour must be a valid number!", "danger")
            return redirect(url_for('edit_lot', lot_id=lot_id))

        # --- Update lot fields ---
        lot.lotname = lotname
        lot.lotaddress = lotaddress
        lot.pincode = pincode

        # --- Commit to DB ---
        db.session.commit()
        flash("✅ Parking lot updated successfully!", "success")
        return redirect(url_for('admin_dashboard', username='Gayathri'))

    return render_template('edit_lot.html', lot=lot)


# ----------------- Delete Lot -----------------
@app.route('/lots/delete/<int:lot_id>', methods=['POST'])
@login_required
def delete_lot(lot_id):
    if not current_user.is_admin:
        abort(403)

    lot = ParkingLot.query.get_or_404(lot_id)

    # ✅ Check if any spot is occupied
    occupied_spots = ParkingSpot.query.filter_by(lot_id=lot_id, status='O').first()
    if occupied_spots:
        flash("❌ Cannot delete lot: One or more spots are currently occupied!", "danger")
        return redirect(url_for('admin_dashboard', username='Gayathri'))

    # ✅ If all spots are available, proceed to delete
    ParkingSpot.query.filter_by(lot_id=lot_id).delete()
    db.session.delete(lot)
    db.session.commit()
    flash("✅ Parking lot deleted successfully!", "success")
    return redirect(url_for('admin_dashboard', username='Gayathri'))


# -----------------Admin view spots -----------------

@app.route('/spots/view/<int:lot_id>')
@login_required
def view_spots(lot_id):
    if not current_user.is_admin:
        abort(403)
    lot = ParkingLot.query.get_or_404(lot_id)
    spots = ParkingSpot.query.filter_by(lot_id=lot_id).all()
    spot_data = []
    for spot in spots:
        active_booking = Booking.query.filter_by(spot_id=spot.s_id, status='Active').first()
        user_name = active_booking.user.username if active_booking else None
        spot_data.append({
            'spot': spot,
            'user': user_name
        })
    return render_template('view_spots.html', lot=lot, spot_data=spot_data)
# ----------------- Admin Dashboard -----------------
@app.route('/admin_dashboard/<string:username>')
def admin_dashboard(username):
    total_lots = ParkingLot.query.count()
    total_spots = ParkingSpot.query.count()
    active_bookings = Booking.query.filter_by(status='Active').count()
    total_users = User.query.count()
    lots = ParkingLot.query.all()
    return render_template(
        'admin_dashboard.html',
        admin_name=username,
        lots=lots,
        total_lots=total_lots,
        total_spots=total_spots,
        active_bookings=active_bookings,
        total_users=total_users
    )
# ----------------- Admin Search -----------------
@app.route('/search', methods=['GET', 'POST'])
@login_required
def search():
    if not current_user.is_admin:  # Only admins can search
        abort(403)

    search_text = request.form.get('searchtext', '').strip()

    users, lots, spots = [], [], []

    if search_text:
        # Search in Users
        users = User.query.filter(
            (User.username.ilike(f"%{search_text}%")) |
            (User.email.ilike(f"%{search_text}%")) |
            (User.mobile.ilike(f"%{search_text}%"))
        ).all()

        # Search in Parking Lots
        lots = ParkingLot.query.filter(
            (ParkingLot.lotname.ilike(f"%{search_text}%")) |
            (ParkingLot.lotaddress.ilike(f"%{search_text}%")) |
            (ParkingLot.pincode.ilike(f"%{search_text}%"))
        ).all()

        # Search in Parking Spots
        spots = ParkingSpot.query.filter(
            ParkingSpot.spotname.ilike(f"%{search_text}%")
        ).all()

    return render_template(
        'Search.html',
        users=users,
        lots=lots,
        spots=spots
    )
# ---------------Admin users -----------------
@app.route('/users')
@login_required
def users():
    if not current_user.is_admin:
        abort(403)

    query = request.args.get('q', '')
    if query:
        users = User.query.filter(
            (User.username.ilike(f"%{query}%")) |
            (User.email.ilike(f"%{query}%")) |
            (User.mobile.ilike(f"%{query}%"))
        ).all()
    else:
        users = User.query.all()

    return render_template('Users.html', users=users)

# ----------------- Booking Spot -----------------
@app.route('/book_lot/<int:lot_id>', methods=['POST'])
@login_required
def book_lot(lot_id):  
    spot = ParkingSpot.query.filter_by(lot_id=lot_id, status='A').first()
    if not spot:
        flash("No spots available in this lot.", "danger")
        return redirect(url_for('dashboard', user=current_user.username))
    
    spot.status = 'O'
    booking = Booking(
        user_id=current_user.id,
        spot_id=spot.s_id,
        booking_time=datetime.utcnow(),
        status='Active'
    )
    db.session.add(booking)
    db.session.commit()
    flash(f"Successfully booked {spot.spotname} in {spot.ParkingLots.lotname}", "success")
    return redirect(url_for('dashboard', user=current_user.username))


# ----------------- Release Spot -----------------
@app.route('/release/<int:booking_id>', methods=['POST'])
@login_required
def release_spot(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    if booking.user_id != current_user.id and not current_user.is_admin:
        abort(403)
    booking.release_time = datetime.utcnow()
    booking.status = 'Vacated'
    booking.spot.status = 'A'
    db.session.commit()
    flash('Spot released successfully!', 'info')
    return redirect(url_for('dashboard', user=current_user.username))
# ----------------- User profile -----------------
@app.route('/edit_profile', methods=['GET', 'POST'])
@login_required
def edit_profile():
    if request.method == 'POST':
        current_user.username = request.form.get('username')
        current_user.email = request.form.get('email')
        current_user.address = request.form.get('address')
        current_user.mobile = request.form.get('mobile')

        # Update password if provided
        new_password = request.form.get('password')
        if new_password:
            current_user.password = new_password  # (Hash if you add security later)

        db.session.commit()
        flash("✅ Profile updated successfully!", "success")
        return redirect(url_for('dashboard', user=current_user.username))

    return render_template('edit_profile.html', user=current_user)

# ----------------- Summary -----------------
@app.route('/summary')
def summary():
    lots = ParkingLot.query.all()
    total_lots = len(lots)
    total_spots = sum(lot.max_spots for lot in lots)

    bookings = Booking.query.all()
    total_revenue = 0
    lot_names = []
    revenue_data = []

    for lot in lots:
        lot_names.append(lot.lotname)
        lot_revenue = 0
        for spot in lot.spots:
            for booking in spot.bookings:
                if booking.release_time:
                    duration = (booking.release_time - booking.booking_time).total_seconds() / 3600
                    lot_revenue += duration * lot.price_per_hour
        revenue_data.append(round(lot_revenue, 2))
        total_revenue += lot_revenue

    total_users = User.query.count()
    active_users = Booking.query.with_entities(Booking.user_id).filter_by(status='Active').distinct().count()
    inactive_users = total_users - active_users

    return render_template('summary.html',
                           total_lots=total_lots,
                           total_spots=total_spots,
                           total_users=total_users,
                           total_revenue=round(total_revenue, 2),
                           lot_names=lot_names,
                           revenue_data=revenue_data,
                           active_users=active_users,
                           inactive_users=inactive_users)




# ----------------- Admin bookings -----------------


@app.route('/admin/bookings')
@login_required
def view_bookings():
    if not current_user.is_admin:
        abort(403)

    bookings = (
        db.session.query(Booking)
        .join(User, Booking.user_id == User.id)
        .join(ParkingSpot, Booking.spot_id == ParkingSpot.s_id)
        .join(ParkingLot, ParkingSpot.lot_id == ParkingLot.p_id)
        .order_by(Booking.booking_time.desc())
        .all()
    )

    return render_template('admin_bookings.html', bookings=bookings)

# ----------------- Run -----------------
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        create_auto_admin()
    app.run(debug=True)
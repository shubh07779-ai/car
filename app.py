from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from datetime import datetime
from werkzeug.utils import secure_filename
import os
import pymysql

app = Flask(__name__)
app.secret_key = "wdwijdwqdjwqdjdwjn"
app.config["UPLOAD_FOLDER"] = "static/images"

def get_db_connection():
    return pymysql.connect(
        host="localhost",
        user="root",
        password="",
        database="car_rental",
        cursorclass=pymysql.cursors.DictCursor
    )


@app.route("/", methods= ['GET','POST'])
def home():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("select * from cars where status='Available'")
    cars = cursor.fetchall()
    total_car = len(cars)

    cursor.execute("select * from services")
    services = cursor.fetchall()
    conn.close()


    return render_template("index.html", cars = cars, services = services, total_car = total_car)

@app.route("/services", methods= ['GET'])
def services():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("select * from services")
    services = cursor.fetchall()
    conn.close()

    return render_template("services.html", services = services)

@app.route("/cars", methods = ['GET'])
def cars():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("select * from cars where status='Available'")
    cars = cursor.fetchall()
    conn.close()
    return render_template("cars.html",cars = cars)

@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/contact", methods=['GET'])
def contact_page():
    return render_template("contact.html")

@app.route("/contact", methods = ['POST'])
def contact():
    if request.method == 'POST':
       
       name = request.form['name']
       email = request.form['email']
       subject = request.form['subject']
       message = request.form['message'] 

       if name and email and subject and message :
            conn = get_db_connection()
            cursor = conn.cursor()
            sql = "insert into contact_messages (name, email, subject, message, created_at) values (%s, %s, %s, %s, NOW())"
            cursor.execute(sql, (name, email, subject, message))
            conn.commit()
            
            conn.close()
    return redirect(url_for("contact_page"))

@app.route("/login", methods = ['GET'])
def login_page():
    return render_template("login.html")

@app.route("/login", methods = ['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        conn = get_db_connection()
        cursor = conn.cursor()
        
        if email and password:
            sql = "select * from users where email = %s and password = %s LIMIT 1"
            cursor.execute(sql, (email, password))
            user = cursor.fetchone()
            cursor.close()
            conn.close()

            if user:
                session['id'] = user['id']
                return redirect(url_for("cars"))
            else:
                flash("Invalid Email or Password", "error")
                return redirect(url_for("login"))
    return render_template("login.html")

@app.route("/signup", methods = ['GET'])
def signup_page():
    return render_template("signup.html")

@app.route("/signup", methods = ['POST'])
def signup():
    if request.method == 'POST':

        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        password = request.form['password']
        address = request.form['address']

        conn = get_db_connection()
        cursor = conn.cursor()

        sql = "select email from users where email = %s"
        cursor.execute(sql, (email, ))
        exitst_user = cursor.fetchone()

        if exitst_user:
            cursor.close()
            conn.close()
            flash("Email is already exist.","error")
            return redirect(url_for("signup_page"))
        
        if name and email and phone and password and address: 
            sql = "insert into users (name, email, phone, password, address, created_at) values (%s, %s, %s, %s, %s, NOW())"

            cursor.execute(sql, (name, email, phone, password, address))
            conn.commit()
            cursor.close()
            conn.close()

    return redirect(url_for("login_page"))

@app.route("/profile", methods = ['GET'])
def profile():

    if "id" in session:
        conn = get_db_connection()
        cursor = conn.cursor()
        sql = "select * from users where id = %s"
        cursor.execute(sql, (session['id'], ))
        user = cursor.fetchone()


        sql = "SELECT b.*, c.car_name, c.image FROM bookings b JOIN cars c ON b.car_id = c.id WHERE b.user_id = %s"
        cursor.execute(sql, (session['id'], ))
        bookings = cursor.fetchall()


        return render_template("profile.html", user = user, bookings = bookings)
    return redirect(url_for("login_page"))

@app.route("/logout")
def logout():
    session.clear()  
    return redirect(url_for("home"))


@app.route("/booking/<int:car_id>")
def booking(car_id):
    if "id" not in session:
        return redirect(url_for("login_page"))

    conn = get_db_connection()
    cursor = conn.cursor()
    sql = "select * from cars where id = %s"
    cursor.execute(sql, (car_id, ))
    car = cursor.fetchone()

    sql = "select * from users where id = %s"
    cursor.execute(sql, (session['id'], ))
    user = cursor.fetchone()

    cursor.close()
    conn.close()
    return render_template("booking.html", car = car, user = user)

@app.route("/confirm_booking/<int:car_id>", methods=['POST'])
def confirm_booking(car_id):
    if request.method == 'POST':

        if "id" not in session: 
            return redirect(url_for("login_page"))

        conn = get_db_connection()
        cursor = conn.cursor()
        sql = "select * from cars where id = %s"
        cursor.execute(sql, (car_id, ))
        car = cursor.fetchone()
        price = car['price_per_day']


        pickup_location = request.form['pickup_location']
        drop_location = request.form['drop_location']
        pickup_date = datetime.strptime(request.form['pickup_date'], "%m/%d/%Y").date()
        return_date = datetime.strptime(request.form['return_date'], "%m/%d/%Y").date()

        days = (return_date - pickup_date).days + 1
        total_amount = price * days
        booking_date = datetime.now()

        if pickup_location and drop_location and pickup_date and return_date:
            sql = "insert into bookings (user_id, car_id, pickup_location, drop_location, pickup_date, return_date, days, total_amount, booking_date) values (%s, %s, %s, %s, %s, %s, %s, %s, %s)"

            cursor.execute(sql, (session['id'], car_id, pickup_location, drop_location, pickup_date, return_date, days, total_amount, booking_date))

            sql = "update cars set status = 'Booked' where id = %s"
            cursor.execute(sql, (car_id,))
            conn.commit()

            booking = {
                "pickup_location": pickup_location,
                "drop_location": drop_location,
                "pickup_date": pickup_date,
                "return_date": return_date,
                "days":days
            }

            cursor.close()
            conn.close()

            flash("Car booked successfully!", "success")
            return render_template("booking_success.html", car = car, booking = booking,days = days, total_amount = total_amount)

@app.route("/edit/<int:id>")
def edit(id):
    if "id" not in session:
        return redirect("login_page")

    conn = get_db_connection()
    cursor = conn.cursor()
    sql = "select * from users where id = %s"
    cursor.execute(sql, (session['id'], ))
    user = cursor.fetchone()
    return render_template("update_profile.html", user = user)

@app.route("/update", methods = ['POST'])
def update():

    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        address = request.form['address']

        conn = get_db_connection()
        cursor = conn.cursor()

        sql = "update users set name = %s, email = %s, phone = %s, address = %s where id = %s"
        cursor.execute(sql, (name, email, phone, address, session['id']))
        conn.commit()
        cursor.close()
        conn.close()
        return redirect(url_for("profile"))

@app.route("/admin/login", methods = ['GET', 'POST'])
def admin():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        if email and password:
            conn = get_db_connection()
            cursor = conn.cursor()
            sql = "select * from admin where username = %s and password = %s"
            cursor.execute(sql, (email, password))
            admin = cursor.fetchone()
            cursor.close()
            conn.close()
            if admin:
                session['admin_id'] = admin['id']
                # print("SESSION:", session)
                return redirect(url_for("admin_dashboard"))

        flash("Invalid Email or Password", "error")
        return redirect(url_for("admin"))
    return render_template("admin.html")

@app.route("/admin_dashboard")
def admin_dashboard():
    if "admin_id" not in session:
        abort(404)

    
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("select count(*) as total_cars, sum(status = 'Available') as available_cars from cars")
    cars = cursor.fetchone()
    total_cars = cars['total_cars']
    available_cars = cars['available_cars']

    cursor.execute("select count(*) as total_users from users")
    users = cursor.fetchone()

    cursor.execute("select count(*) as total_messages from contact_messages")
    messages = cursor.fetchone()

    cursor.execute("select count(*) as total_bookings, sum(booking_status = 'Pending') as 'pending_bookings' from bookings")
    bookings = cursor.fetchone()
    total_bookings = bookings['total_bookings']
    pending_bookings = bookings['pending_bookings']

    cursor.close()
    conn.close()

    return render_template("admin_dashboard.html",available_cars = available_cars, total_cars = total_cars, users = users, messages = messages, pending_bookings = pending_bookings, total_bookings = total_bookings)

@app.route("/admin_cars", methods = ['GET'])
def admin_cars():
    if "admin_id" not in session:
        abort(404)

    conn = get_db_connection()
    cursor = conn.cursor()
    # sql = "select * from cars"
    cursor.execute("select * from cars")
    cars = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template("admin_cars.html", cars = cars)

@app.route("/admin_bookings")
def admin_bookings():
    if "admin_id" not in session:
        abort(404)

    conn = get_db_connection()
    cursor = conn.cursor()
    # sql = "select * from cars"
    cursor.execute("select * from bookings b inner join users u on b.user_id = u.id inner join cars c on b.car_id = c.id ORDER BY b.id ASC")
    bookings = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template("admin_bookings.html", bookings = bookings)

@app.route("/users")
def users():
    if "admin_id" not in session:
        abort(404)

    conn = get_db_connection()
    cursor = conn.cursor()
    sql = "select * from users"
    cursor.execute(sql)
    users = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template("users.html", users = users)

@app.route("/admin_services")
def admin_services():
    if "admin_id" not in session:
        abort(404)

    conn = get_db_connection()
    cursor = conn.cursor()
    sql = "select * from services"
    cursor.execute(sql)
    services = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template("admin_services.html", services = services)

@app.route("/admin_messages")
def admin_messages():
    if "admin_id" not in session:
        abort(404)

    conn = get_db_connection()
    cursor = conn.cursor()
    sql = "select * from contact_messages"
    cursor.execute(sql)
    messages = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template("admin_messages.html", messages = messages)

@app.route("/car_edit/<int:id>", methods = ['GET', 'POST'])
def car_edit(id):
    if "admin_id" not in session:
        abort(404)

    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == 'POST':
        name = request.form['name']
        price = request.form['price']
        doors = request.form['doors']
        seats = request.form['seats']
        transmission = request.form['transmission']
        min_age = request.form['min_age']
        status = request.form['status']
        cursor.execute("select * from cars where id = %s", (id, ))
        car = cursor.fetchone()

        image = car["image"]

        image_file = request.files.get("image")

        if image_file and image_file.filename:
            filename = secure_filename(image_file.filename)

            image_file.save(
                os.path.join(app.config["UPLOAD_FOLDER"], filename)
            )

            image = filename

        sql = "update cars set car_name = %s, image = %s, price_per_day = %s, doors = %s, seats = %s, transmission = %s, min_age = %s, status = %s where id = %s"
        cursor.execute(sql, (name, image, price, doors, seats, transmission, min_age, status, id))
        conn.commit()
        cursor.close()
        conn.close()
        return redirect(url_for("admin_cars"))
        
    sql = "select * from cars where id = %s"
    cursor.execute(sql, (id, ))
    car = cursor.fetchone()
    cursor.close()
    conn.close()

    return render_template("car_edit.html", car = car)

@app.route("/message_delete/<int:id>")
def message_delete(id):
    if "admin_id" not in session:
        abort(404)

    conn = get_db_connection()
    cursor = conn.cursor()
    sql = "delete from contact_messages where id = %s"
    cursor.execute(sql, (id, ))
    conn.commit()
    cursor.close()
    conn.close()

    return redirect(url_for("admin_messages"))

@app.route("/edit_services/<int:id>", methods = ['GET','POST'])
def edit_services(id):
    if "admin_id" not in session:
        abort(404)

    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == 'POST':
        service_name = request.form['name']
        description = request.form['description']
        icon = request.form['icon']

        sql = "update services set service_name = %s, description = %s, icon = %s where id = %s"
        cursor.execute(sql, (service_name, description, icon, id))
        conn.commit()
        cursor.close()
        conn.close()
        return redirect(url_for("admin_services", id = id))
        
    sql = "select * from services where id = %s"
    cursor.execute(sql, (id, ))
    service = cursor.fetchone()
    cursor.close()
    conn.close()

    return render_template("edit_services.html", service = service)

@app.route("/delete_services/<int:id>")
def delete_services(id):
    if "admin_id" not in session:
        abort(404)

    conn = get_db_connection()
    cursor = conn.cursor()
    sql = "delete from services where id = %s"
    cursor.execute(sql, (id, ))
    conn.commit()
    cursor.close()
    conn.close()

    return redirect(url_for("admin_services"))

@app.route("/add_services", methods= ['GET','POST'])
def add_services():
    if "admin_id" not in session:
        abort(404)

    if request.method == 'POST':
        service_name = request.form['name']
        description = request.form['description']
        icon = request.form['icon']

        conn = get_db_connection()
        cursor = conn.cursor()

        if service_name and description and icon:
            sql = "insert into services (service_name, description, icon) values (%s, %s, %s)"
            cursor.execute(sql, (service_name, description, icon))
            conn.commit()
            cursor.close()
            conn.close()
            return redirect(url_for("admin_services"))
    return render_template("add_services.html")

@app.route("/add_car", methods = ['GET', 'POST'])
def add_car():
    if "admin_id" not in session:
        abort(404)

    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == 'POST':
        name = request.form['name']
        price = request.form['price']
        doors = request.form['doors']
        seats = request.form['seats']
        transmission = request.form['transmission']
        min_age = request.form['min_age']
        image_file = request.files.get("image")
        image = None

        if image_file and image_file.filename:
            filename = secure_filename(image_file.filename)

            image_file.save(
                os.path.join(app.config["UPLOAD_FOLDER"], filename)
            )

            image = filename

        sql = "insert into cars (car_name, image, price_per_day, doors, seats, transmission, min_age) values (%s, %s, %s, %s, %s, %s, %s)"
        cursor.execute(sql, (name, image, price, doors, seats, transmission, min_age))
        conn.commit()
        cursor.close()
        conn.close()
        return redirect(url_for("admin_cars"))

    return render_template("add_car.html")

@app.route("/admin_booking_view/<int:id>", methods = ['GET','POST'])
def admin_booking_view(id):
    if "admin_id" not in session:
        abort(404)

    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == 'POST':
        pickup_location = request.form['pickup_location']
        drop_location = request.form['drop_location']
        pickup_date = datetime.strptime(request.form['pickup_date'], "%Y-%m-%d").date()
        return_date = datetime.strptime(request.form['return_date'], "%Y-%m-%d").date()
        days = request.form["days"]
        total_amount = request.form["total_amount"]
        booking_status = request.form["booking_status"]

        sql = "select car_id from bookings where id = %s"
        cursor.execute(sql, (id, ))
        carid = cursor.fetchone()
        car_id = carid['car_id']

        sql = "update bookings set pickup_location = %s, drop_location = %s, pickup_date = %s, return_date = %s, days = %s, total_amount = %s, booking_status = %s where id = %s"

        cursor.execute(sql, (pickup_location, drop_location, pickup_date, return_date, days, total_amount, booking_status, id))

        if booking_status in ["Completed", "Cancelled"]:
            sql = "update cars set status = 'Available' where id = %s"
            cursor.execute(sql, (car_id, ))

        elif booking_status in ["Pending", "Approved"]:
            sql = "update cars set status = 'Booked' where id = %s"
            cursor.execute(sql, (car_id, ))

        conn.commit()
        cursor.close()
        conn.close()
        return redirect(url_for("admin_bookings"))

    cursor.execute("select * from bookings b inner join users u on b.user_id = u.id inner join cars c on b.car_id = c.id where b.id = %s", (id, ))
    bookings = cursor.fetchone()
    cursor.close()
    conn.close()
    return render_template("admin_booking_view.html", bookings = bookings)

if __name__ == '__main__':
    app.run(debug = True)
from flask import Flask, render_template, request, url_for, redirect, abort, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin, LoginManager, login_user, login_required, logout_user, current_user
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import or_
from datetime import date , timedelta, datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret'
app.config['SQLALCHEMY_DATABASE_URI']= 'sqlite:///hospital.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db= SQLAlchemy(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'


class User(UserMixin, db.Model):
    __tablename__ = 'user'
    id = db.Column(db.Integer, primary_key = True, autoincrement = True)
    username = db.Column(db.String(100), nullable = False, unique = True)
    password = db.Column(db.String(100), nullable = False)
    role = db.Column(db.String(20), nullable = False, default='patient')
    status = db.Column(db.String(15), default='active' )

    patient_profile = db.relationship('Patient', backref='user', uselist=False, cascade = 'all, delete-orphan')
    doctor_profile = db.relationship('Doctor', backref='user', uselist = False, cascade = 'all, delete-orphan')

class Patient(db.Model):
    __tablename__ = 'patient'
    id = db.Column(db.Integer, primary_key = True, autoincrement=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('user.id'), unique = True, nullable = False)
    name = db.Column(db.String(200), nullable = False)
    gender = db.Column(db.String(10), nullable = True)
    phone = db.Column(db.String(15), nullable = True)
    address = db.Column(db.String(500), nullable = True)

    appointments = db.relationship('Appointment', backref='patient', cascade = 'all, delete-orphan')
    histories = db.relationship('PatientHistory', backref='patient', cascade = 'all, delete-orphan')

class Doctor(db.Model):
    __tablename__ = 'doctor'
    id = db.Column(db.Integer, primary_key = True, autoincrement = True)
    doctor_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable = False, unique = True)
    name = db.Column(db.String(25), nullable= False)
    department_id = db.Column(db.Integer, db.ForeignKey('department.id'),nullable = False)
    qualification = db.Column(db.String(200), nullable= False)
    experience = db.Column(db.String(5), nullable = True)
    about = db.Column(db.String(800), nullable= False)

    availability = db.relationship('Availability', backref='doctor', cascade = 'all, delete-orphan')
    appointments = db.relationship('Appointment', backref='doctor', cascade = 'all, delete-orphan')
    histories = db.relationship('PatientHistory', backref='doctor', cascade = 'all, delete-orphan')


class PatientHistory(db.Model):
    __tablename__ = 'patienthistory'
    id = db.Column(db.Integer, primary_key = True, autoincrement = True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id', ondelete='CASCADE'), nullable = False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor.id', ondelete='CASCADE'), nullable = False)
    dateofupdate = db.Column(db.Date)
    visit_type = db.Column(db.String(20), nullable = False)
    test_done = db.Column(db.String(50), nullable = False)
    diagnosis = db.Column(db.String(300), nullable = False)
    prescription = db.Column(db.String(500), nullable = False)
    medicines = db.Column(db.String(100), nullable = False)

class Department(db.Model):
    __tablename__ = 'department'
    id = db.Column(db.Integer, primary_key = True, autoincrement = True)
    name = db.Column(db.String(25), nullable= False)
    description = db.Column(db.String(500), nullable= False)

    doctors = db.relationship('Doctor', backref='department')

class Appointment(db.Model):
    __tablename__ = 'appointment'
    id = db.Column(db.Integer, primary_key = True, autoincrement = True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id', ondelete='CASCADE'))
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor.id',ondelete='CASCADE'))
    date = db.Column(db.Date)
    time_slot = db.Column(db.String(40))
    status = db.Column(db.String(20), default = 'Booked')

class Availability(db.Model):
    __tablename__ = 'availability'
    id = db.Column(db.Integer, primary_key = True, autoincrement = True)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor.id', ondelete='CASCADE'))
    date = db.Column(db.Date)
    morning = db.Column(db.Boolean, default = True)
    evening = db.Column(db.Boolean, default = True)


def role_required(*roles):
    def wrapper(f):
        @wraps(f)
        def checkforrole(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for('login'))
            if current_user.role not in roles:
                return abort(403)
            return f(*args, **kwargs)
        return checkforrole
    return wrapper


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/logout')
def logout():
    logout_user()
    flash("Logout successful", "success")
    return redirect('login')

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method=='GET':
        return render_template('register.html')
    else:
        username = request.form['username'] 
        password = request.form['password']

        userexists = User.query.filter_by(username=username).first()

        if userexists:
            flash('Username Already Exists', "error")
            return redirect(url_for('register'))
        
        passwordhash = generate_password_hash(password)
        new_user = User(username = username, password = passwordhash)

        db.session.add(new_user)
        db.session.commit()

        flash("Registration Succesful!", "success")
        return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method=='GET':
        if current_user.is_authenticated:
            flash('Account already Logged in', 'success')
            return redirect(url_for('dashboard'))
        return render_template('login.html')
    else:
        username = request.form['username'] 
        password = request.form['password']

        user = User.query.filter_by(username=username).first()

        if not user:
            flash("Invalid Username or Password", "error")
            return redirect(url_for('login'))

        if user.status == 'blacklist':
            return render_template('blacklist.html')

        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid Username or Password', 'error')
            return redirect(url_for('login'))


@app.route('/dashboard')
@login_required
def dashboard():
    if current_user.role == 'patient':
        if current_user.status != 'blacklist':
            patient = current_user.patient_profile
            if not patient:
                return redirect(url_for('editpatientprofile'))
            patientid = patient.id
            appointments = Appointment.query.filter_by(patient_id = patientid).filter(Appointment.date >= date.today()).all()
            department = Department.query.all()
            return render_template('patient_dashboard.html', user=current_user, appointments = appointments, department=department)
        else:
            return render_template('blacklist.html')
    elif current_user.role == 'doctor':
        if current_user.status != 'blacklist':
            doctor = current_user.doctor_profile
            appointments = Appointment.query.filter_by(doctor_id=doctor.id).filter(Appointment.date >= date.today()).filter(Appointment.status != 'Completed').join(Patient).join(User).filter(User.status == 'active').order_by(Appointment.date.asc()).all()
            return render_template('doctor_dashboard.html', user=current_user, appointments = appointments)
        else:
            return render_template('blackist.html')
    elif current_user.role == 'admin':
        ### for showing counts ###
        query= request.args.get('search', '').strip()
        doctor_all = Doctor.query.join(User, Doctor.doctor_id == User.id).filter(User.status == 'active').all()
        patient_all = Patient.query.join(User, Patient.patient_id == User.id).filter(User.status == 'active').all()
        all_appointments = Appointment.query.filter(Appointment.date >= date.today()).order_by(Appointment.date.asc()).all()
        appointment_all = [a for a in all_appointments if a.doctor.user.status == 'active' and a.patient.user.status == 'active']
        ###
        if query:
            doctor = Doctor.query.join(User).filter(or_(Doctor.name.ilike(f"%{query}%"), User.username.ilike(f"%{query}%"))).all()
            patient = Patient.query.join(User).filter(or_(Patient.name.ilike(f"%{query}%"), User.username.ilike(f"%{query}%"))).all()
            department = Department.query.filter(Department.name.ilike(f"%{query}%")).all()
        
        else:
            doctor = Doctor.query.join(User, Doctor.doctor_id == User.id).filter(User.status == 'active').limit(5).all()
            patient = Patient.query.join(User, Patient.patient_id == User.id).filter(User.status == 'active').limit(5).all()
            department = Department.query.all()
        #for limit(5) list
        all_appointment = Appointment.query.order_by(Appointment.date.asc()).limit(5).all()
        appointment = [a for a in all_appointment if a.doctor.user.status == 'active' and a.patient.user.status == 'active']
        return render_template('admin_dashboard.html', appointment_all = appointment_all, doctor_all = doctor_all, patient_all = patient_all, user=current_user, doctor = doctor, patient = patient, department = department, appointment= appointment, query=query)
    else:
        return redirect(url_for('logout'))


@app.route('/editpatientprofile', methods=['GET', 'POST'])
@login_required
@role_required('patient')
def editpatientprofile():
    if request.method == 'POST':
        name = request.form['name']
        phone = request.form['phone']
        gender = request.form['gender']
        address = request.form['address']

        infoexists = Patient.query.filter_by(patient_id=current_user.id).first()

        if infoexists:
            infoexists.name = name
            infoexists.phone = phone
            infoexists.gender = gender
            infoexists.address = address
        else:
            profileinfo = Patient(patient_id=current_user.id, gender=gender, name=name, phone=phone, address=address)
            db.session.add(profileinfo)
        db.session.commit()
        flash('Profile Updates', 'success')
        return redirect('dashboard')
    return render_template('editpatientprofile.html')


@app.route('/addnewdoctor', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def addnewdoctor():
    if request.method=='POST':
        username = request.form['username']
        password = request.form['password']
        name = request.form['name']
        department = request.form['department']
        qualification = request.form['qualification']
        experience = request.form['experience']
        about = request.form['about']

        userexists = User.query.filter_by(username=username).first()

        if userexists:
            flash('Username already exists', 'error')
            return redirect(url_for('addnewdoctor'))
        passwordhash = generate_password_hash(password)
        new_user = User(username = username, password = passwordhash, role='doctor')
        db.session.add(new_user)
        db.session.flush()

        new_doctor = Doctor(doctor_id = new_user.id, name = name, department_id = department, qualification = qualification, experience= experience, about=about)
        db.session.add(new_doctor)

        db.session.commit()
        flash('New Doctor Added', 'success')
        return redirect(url_for('dashboard'))

    return render_template('addnewdoctor.html', department = Department.query.all())


@app.route('/createnewdepartment', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def createnewdepartment():
    if request.method=='POST':
        name = request.form['name']
        description = request.form['description']

        departmentexist = Department.query.filter_by(name=name).first()

        if departmentexist:
            flash("Department with this name already exists", 'error')
            return redirect(url_for('createnewdepartment'))
        else:
            new_dep = Department(name = name, description=description)
            db.session.add(new_dep)
            db.session.commit()
            flash('Department created successfully', 'success')
            return redirect(url_for('dashboard'))
    else:
        return render_template('createnewdepartment.html')
    
@app.route('/aboutdepartment/<dep_id>')
@login_required
def aboutdepartment(dep_id):
    department = Department.query.get_or_404(dep_id)
    return render_template('aboutdepartment.html', department=department, doctor = department.doctors)

@app.route('/aboutdoctor/<id>')
@login_required
def aboutdoctor(id):
    doctor = Doctor.query.filter_by(id=id).first()
    return render_template('aboutdoctor.html', doctor = doctor)

@app.route('/aboutpatient/<id>')
@login_required
@role_required('admin', 'doctor')
def aboutpatient(id):
    patient = Patient.query.filter_by(id=id).first()
    return render_template('aboutpatient.html', patient = patient)

@app.route('/provideavailability', methods = ['GET','POST'])
@login_required
@role_required('doctor')
def provideavailability():
    weekdates = [date.today()+ timedelta(days=i) for i in range(7)]
    doctor = current_user.doctor_profile
    
    doctorid = doctor.id

    try:
        Availability.query.filter(Availability.date < date.today()).delete()
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        pass
    
    if request.method == 'POST':
        for d in weekdates:
            morning = f'morning_{d}'
            evening = f'evening_{d}'

            availability = Availability.query.filter_by(doctor_id = doctorid, date = d).first()

            if not availability:
                availability = Availability(doctor_id = doctorid, date = d)

            availability.morning = morning in request.form
            availability.evening = evening in request.form

            db.session.add(availability)

        db.session.commit()
        flash('Availability succesfully updated', 'success')
        return redirect(url_for('dashboard'))
    
    availabilities = {d: Availability.query.filter_by(doctor_id=doctorid, date=d).first() for d in weekdates}
    return render_template('provide_availability.html', weekdates = weekdates, availabilities=availabilities)


@app.route('/checkavailability/<int:doctor_id>', methods = ['GET', 'POST'])
@login_required
def checkaval(doctor_id):
    weekdates = [date.today()+timedelta(days=i) for i in range(7)]
    doctor = Doctor.query.get_or_404(doctor_id)
    patient_id = current_user.patient_profile.id

    if request.method == 'POST':
        for d in weekdates:
            morning = f'morning_{d}'
            evening = f'evening_{d}'

            availability =Availability.query.filter_by(date=d, doctor_id=doctor.id).first()
            if not availability:
                continue

            if morning in request.form and availability.morning:
                exisiting = Appointment.query.filter_by(patient_id = patient_id, doctor_id=doctor.id, date=d, time_slot ='morning').first()

                if not exisiting:
                    appointment = Appointment(patient_id = patient_id, doctor_id=doctor.id, date=d, time_slot ='morning', status='Booked')
                    db.session.add(appointment)
                    availability.morning = False
                    flash('Appointment created', 'success')


            elif morning not in request.form:
                exisiting = Appointment.query.filter_by(patient_id = patient_id, doctor_id=doctor.id, date=d, time_slot ='morning').first()

                if exisiting:
                    db.session.delete(exisiting)
                    availability.morning = True


            if evening in request.form and availability.evening:
                exisiting = Appointment.query.filter_by(patient_id = patient_id, doctor_id=doctor.id, date=d, time_slot ='evening').first()

                if not exisiting:
                    appointment = Appointment(patient_id = patient_id, doctor_id=doctor.id, date=d, time_slot ='evening', status='Booked')
                    db.session.add(appointment)
                    availability.evening = False


            elif evening not in request.form:
                exisiting = Appointment.query.filter_by(patient_id = patient_id, doctor_id=doctor.id, date=d, time_slot ='evening').first()

                if exisiting:
                    db.session.delete(exisiting)
                    availability.evening = True

         
        db.session.commit()
        return redirect(url_for('dashboard'))
    
    availabilities = {d: Availability.query.filter_by(doctor_id=doctor.id, date=d).first() for d in weekdates}
    patient_bookings = {(a.date, a.time_slot):True for a in Appointment.query.filter_by(patient_id = patient_id, doctor_id = doctor.id).all()}
    all_bookings = {(a.date, a.time_slot): a.patient_id for a in Appointment.query.filter_by(doctor_id=doctor.id).all()}

    return render_template('book_doctor.html', doctor = doctor, weekdates = weekdates, availabilities = availabilities, patient_bookings= patient_bookings, all_bookings=all_bookings)


@app.route('/updatepatienthistory/<int:id>', methods = ['GET', 'POST'])
@login_required
@role_required('doctor', 'admin')
def updatepatienthistory(id):
    if request.method == 'POST':
        patient_id = id
        doctor_id = current_user.doctor_profile.id
        date_today = date.today()
        visit_type = request.form['visit_type']
        test_done = request.form['test_done']
        diagnosis = request.form['diagnosis']
        prescription = request.form['prescription']
        medicines = request.form['medicines']

        patientexists = PatientHistory.query.filter_by(patient_id = patient_id, dateofupdate = date_today, doctor_id = doctor_id).first()
    
        if patientexists:
            patientexists.visit_type = request.form['visit_type']
            patientexists.test_done = request.form['test_done']
            patientexists.diagnosis = request.form['diagnosis']
            patientexists.prescription = request.form['prescription']
            patientexists.medicines = request.form['medicines']
        else:
            patient_history = PatientHistory(patient_id = patient_id, dateofupdate = date_today, doctor_id = doctor_id, visit_type = visit_type, test_done = test_done,
                                         diagnosis = diagnosis, prescription = prescription, medicines = medicines)
        
            db.session.add(patient_history)
        
        db.session.commit()
        flash('Patient history Updated', 'success')
        return redirect(url_for('dashboard'))
    patient = Patient.query.filter_by(id = id).first()
    return render_template('updatepatienthistory.html', id=id, patient = patient)

@app.route('/mypatienthistory/<id>')
@login_required
def mypatienthistory(id):
    if current_user.role == 'patient':
        patient_id = current_user.patient_profile.id
    else:
        patient_id = id
    
    patienthistory = PatientHistory.query.filter_by(patient_id = patient_id).all()
    return render_template('mypatienthistory.html', patienthistory = patienthistory)

@app.route('/doctorpatienthistory')
@login_required
@role_required('doctor', 'admin')
def doctorpatienthistory():
    doctor_id = current_user.doctor_profile.id
    doctorhistory = PatientHistory.query.filter_by(doctor_id= doctor_id).all()

    return render_template('doctorpatienthistory.html', doctorhistory = doctorhistory)


@app.route('/complete/<id>')
@login_required
@role_required('doctor')
def complete(id):
    id = id
    appointment = Appointment.query.filter_by(id = id).first()
    appointment.status = 'Completed'
    db.session.commit()
    return redirect(url_for('dashboard'))

@app.route('/doctorcancelappointment/<id>', methods = ['GET', 'POST'])
@login_required
@role_required('doctor')
def doctorcancelappointment(id):
    appointment = Appointment.query.filter_by(id = id).first()
    appointmentdate = appointment.date
    slot = appointment.time_slot

    availability = Availability.query.filter_by(doctor_id = appointment.doctor_id, date = appointmentdate).first()

    if slot == 'morning':
        availability.morning = True
    elif slot == 'evening':
        availability.evening = True
    
    db.session.delete(appointment)
    db.session.commit()
    flash('Appointment has been cancelled', 'error')
    return redirect(url_for('dashboard'))

@app.route('/patientcancelappointment/<int:id>')
@login_required
def patientcancelappointment(id):
    appointment = Appointment.query.filter_by(id = id).first()
    doctorid = appointment.doctor_id
    appointmentdate = appointment.date
    slot = appointment.time_slot

    availability = Availability.query.filter_by(doctor_id = doctorid, date = appointmentdate).first()

    if slot == 'morning':
        availability.morning = True
    if slot == 'evening':
        availability.evening = True

    db.session.delete(appointment)
    db.session.commit()
    flash('Appointment has been cancelled', 'error')
    return redirect(url_for('dashboard'))

@app.route('/adminupdatedoctor/<id>', methods = ['GET', 'POST'])
@login_required
@role_required('admin')
def adminupdatedoctor(id):
    doctor = Doctor.query.filter_by(id = id).first()
    if request.method == 'POST':
        doctor.name = request.form['name']
        doctor.department_id = request.form['department']
        doctor.qualification = request.form['qualification']
        doctor.experience = request.form['experience']
        doctor.about = request.form['about']

        db.session.commit()
        flash('Doctor Profile Updated', 'success')
        return redirect(url_for('dashboard'))
    department = Department.query.all()
    return render_template('adminupdatedoctor.html', id = id, doctor = doctor, department=department)

@app.route('/admindeleteuser/<id>')
@login_required
@role_required('admin')
def admindeleteuser(id):
    user = User.query.filter_by(id = id).first()
    try:
        db.session.delete(user)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
    flash('User successfully Deleted', 'success')
    return redirect(url_for('dashboard'))


@app.route('/adminedituser/<id>', methods = ['GET', 'POST'])
@login_required
@role_required('admin')
def adminedituser(id):
    patient = Patient.query.filter_by(id = id).first()
    user = patient.user

    if request.method == 'POST':
        user.username = request.form['username']
        password = request.form['password']
        user.password = generate_password_hash(password)

        db.session.commit()
        flash('User information edited successfully', 'success')
        return redirect(url_for('dashboard'))
    
    
    return render_template('adminedituser.html', user = user, patient= patient)


@app.route('/blacklist/<id>')
@login_required
@role_required('admin')
def blacklist(id):
    user = User.query.get(id)

    if user.status == 'blacklist':
        user.status = 'active'
        flash('User unblacklisted', 'success')
    else:
        user.status = 'blacklist'
        flash('User blacklisted', 'success')
    db.session.commit()
    return redirect(url_for('dashboard'))


@app.route('/viewalldoctors')
@login_required
@role_required('admin')
def viewalldoctors(): 
    query = request.args.get('search', '').strip()
    if query:
        doctor = Doctor.query.join(User).filter(or_(Doctor.name.ilike(f"%{query}%"), User.username.ilike(f"%{query}%" ))).all()
    else:
        doctor = Doctor.query.order_by(Doctor.name.asc()).all()

    return render_template('viewalldoctors.html', doctor = doctor, query=query)

@app.route('/viewallpatients')
@login_required
@role_required('admin')
def viewallpatients():
    query = request.args.get('search', '').strip()
    if query:
        patient = Patient.query.join(User).filter(or_(Patient.name.ilike(f"%{query}%"),User.username.ilike(f"%{query}%"))).all()
    else:
        patient = Patient.query.order_by(Patient.name.asc()).all()

    return render_template('viewallpatients.html', patient = patient, query=query)

@app.route('/viewallappointments')
@login_required
@role_required('admin')
def viewallappointments():
    query = request.args.get('search', '').strip()
    if query:
        appointment = Appointment.query.join(Doctor).join(Patient).filter(or_(Doctor.name.ilike(f"%{query}%"), Patient.name.ilike(f"%{query}%"))).all()
    else:
        appointment = Appointment.query.all()
    return render_template('viewallappointments.html', appointment = appointment, query=query)

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        adminusername = 'Admin'
        adminpassword = 'a123'
        checkadmin = User.query.filter_by(role='admin').first()
        if not checkadmin:
            password = generate_password_hash(adminpassword)
            admin = User(username = adminusername, password=password, role='admin')
            db.session.add(admin)
            db.session.commit()
    app.run(debug=True)


from flask import Flask, render_template, request
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin, LoginManager, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash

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
    id = db.Coloumn(db.Integer, primary_key = True, auto_increment = True)
    username = db.Coloumn(db.String(100), nullable = False, unique = True)
    password = db.Coloumn(db.String(100), nullable = False)
    role = db.Coloumn(db.string(20), nullable = False, default='patient')

class Patient(db.Model):
    __tablename__ = 'patient'
    id = db.Coloumn(db.Integer, db.ForeignKey('user.id'), primary_key = True)
    age = db.Coloumn(db.Integer)
    gender = db.Coloumn(db.String(10))
    phone = db.String(15)

class Doctor(db.Model):
    __tablename__ = 'doctor'
    id = db.Coloumn(db.Integer, db.ForeignKey('user.id'), primary_key = True)
    specialization = db.Co



@app.route('/')
def home():
    return render_template('home.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method=='GET':
        return render_template('register.html')
    else:
        pass

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method=='GET':
        return render_template('login.html')
    else:
        pass

if __name__ == "__main__":
    app.run(debug=True)

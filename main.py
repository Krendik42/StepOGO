import datetime
from flask import Flask, request
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField, PasswordField, IntegerField
from wtforms.validators import DataRequired, Length, EqualTo
from werkzeug.utils import redirect
from flask import render_template, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user, UserMixin, LoginManager
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config['SECRET_KEY'] = 'qwertyi'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///site.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

login_manager = LoginManager(app)
login_manager.login_view = 'login'


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


class User(db.Model, UserMixin):
    id = db.Column(db.Integer(), primary_key=True)
    username = db.Column(db.String(50), nullable=False, unique=True)
    password_hash = db.Column(db.String(100), nullable=False)
    created_on = db.Column(db.DateTime(), default=datetime.datetime.utcnow)
    steps = db.relationship('Step', back_populates='user')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Step(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    datetime = db.Column(db.DateTime, nullable=False, default=datetime.datetime.now)
    step = db.Column(db.Integer, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    user = db.relationship('User', back_populates='steps')


class StepForm(FlaskForm):
    step = IntegerField('Введите ваш шаг', validators=[DataRequired()])
    submit = SubmitField('Сохранить')


class RegistrationForm(FlaskForm):
    username = StringField('Имя пользователя', validators=[DataRequired(), Length(min=4, max=25)])
    password = PasswordField('Пароль', validators=[DataRequired()])
    confirm_password = PasswordField('Подтвердите пароль', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Зарегистрироваться')


class LoginForm(FlaskForm):
    username = StringField('Имя пользователя', validators=[DataRequired()])
    password = PasswordField('Пароль', validators=[DataRequired()])
    submit = SubmitField('Войти')

@app.route('/', methods=['GET', 'POST'])
@login_required
def index():
    form = StepForm()
    if form.validate_on_submit():
        new_step = Step(step=form.step.data, user_id=current_user.id)
        db.session.add(new_step)
        db.session.commit()
        return redirect(url_for('index'))
    latest_steps = Step.query.filter_by(user_id=current_user.id) \
        .order_by(Step.datetime.desc()) \
        .limit(5) \
        .all()
    return render_template('index.html', form=form, latest_steps=latest_steps)


@app.route('/login/', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter(User.username == form.username.data).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            return redirect(url_for('index'))
        else:
            flash('Вход не выполнен! Проверьте логин или пароль', 'alert-danger')
    return render_template('login.html', form=form)


@app.route('/registration/', methods=['GET', 'POST'])
def registration():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = RegistrationForm()
    if form.validate_on_submit():
        existing_user = User.query.filter(User.username == form.username.data).first()
        if existing_user:
            flash('Данный пользователь уже существует!', 'alert-danger')
            return render_template('registration.html', form=form)
        user = User()
        user.username = form.username.data
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash('Регистрация прошла успешно!')
        return redirect(url_for('login'))
    return render_template('registration.html', form=form)


@app.route('/history/', methods=['GET', 'POST'])
@login_required
def history():
    step_list_from_db = Step.query.filter_by(user_id=current_user.id).order_by(Step.datetime.desc()).all()
    history = []
    for item in step_list_from_db:
        history.append({
            "data": item.datetime.strftime("%d.%m.%y %H:%M:%S"),
            "steps": item.step
        })
    return render_template('history.html', history=history)


@app.route('/logout/')
@login_required
def logout():
    logout_user()
    flash('Вы вышли из аккаунта.', 'alert-info')
    return redirect(url_for('index'))


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        print("База данных и таблицы созданы/обновлены.")
    app.run(debug=True)
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, TextAreaField, IntegerField, SelectField
from wtforms.validators import DataRequired, Length, Email, EqualTo, NumberRange

class RegistrationForm(FlaskForm):
    username = StringField('Имя пользователя', validators=[DataRequired(), Length(min=2, max=20)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Пароль', validators=[DataRequired()])
    confirm_password = PasswordField('Подтвердите пароль', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Зарегистрироваться')

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Пароль', validators=[DataRequired()])
    submit = SubmitField('Войти')

class GameForm(FlaskForm):
    title = StringField('Название игры', validators=[DataRequired()])
    description = TextAreaField('Описание')
    genre = StringField('Жанр')
    release_year = IntegerField('Год выпуска', validators=[NumberRange(min=1970, max=2030)])
    submit = SubmitField('Добавить игру')

class ReviewForm(FlaskForm):
    text = TextAreaField('Комментарий', validators=[DataRequired()])
    score = SelectField('Оценка', choices=[(1, '1'), (2, '2'), (3, '3'), (4, '4'), (5, '5')], coerce=int, validators=[DataRequired()])
    submit = SubmitField('Отправить')
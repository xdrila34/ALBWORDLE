# forms.py - WTForms for input validation and CSRF

from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, Email, Optional

class SuggestionForm(FlaskForm):
    word = StringField('Suggested Word (5 letters)', validators=[DataRequired(), Length(5, 5)])
    email = StringField('Email (optional)', validators=[Optional(), Email()])
    comment = TextAreaField('Comment (optional)', validators=[Optional()])
    submit = SubmitField('Submit')

class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class AddWordForm(FlaskForm):
    word = StringField('New Word (5 letters)', validators=[DataRequired(), Length(5, 5)])
    submit = SubmitField('Add')

class ApproveForm(FlaskForm):
    submit = SubmitField('Approve')
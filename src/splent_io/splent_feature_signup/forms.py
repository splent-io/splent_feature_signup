from flask_babel import lazy_gettext as _l
from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField, PasswordField
from wtforms.validators import DataRequired, Email, Length


class SignupForm(FlaskForm):
    """What opening an account takes: an address and a password.

    It used to ask for a name and a surname as well, which nothing stored:
    the account has no such columns and no installed feature kept them. A
    feature that does keep a profile refines this form with its own fields,
    and the signup passes every field it adds on to the user-registered
    signal (see routes.py).
    """

    # Lazy, so each request renders the labels in its own language rather
    # than the one active when the module was imported.
    email = StringField(_l("Email"), validators=[DataRequired(), Email()])
    # The same rule as the admin panel's account form.
    password = PasswordField(
        _l("Password"),
        validators=[
            DataRequired(),
            Length(min=8, message=_l("At least 8 characters.")),
        ],
    )
    submit = SubmitField(_l("Create account"))

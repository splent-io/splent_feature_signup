"""The sign-up form, and the fields other features add to it.

``SignupForm`` asks for what opening an account takes: an address and a
password, twice when the product says so. Another feature asks for more by
registering a field, and the form a request gets is built from
``SignupForm`` plus whatever is registered at that moment::

    from flask_babel import lazy_gettext as _l
    from wtforms import StringField
    from wtforms.validators import DataRequired, Length

    from splent_io.splent_feature_signup.forms import register_signup_field

    def init_feature(app):
        register_signup_field(
            "name",
            StringField(_l("Name"), validators=[DataRequired(), Length(max=100)]),
            order=10,
        )

Each registered field is drawn on the page and its value travels on the
user-registered signal, under its own name, for the feature that keeps it.
"""

from flask_babel import gettext as _
from flask_babel import lazy_gettext as _l
from flask_wtf import FlaskForm
from wtforms import HiddenField, PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, ValidationError

#: The shortest password when auth has no password policy of its own: what
#: the form asked for before that policy existed.
FALLBACK_MIN_PASSWORD_LENGTH = 8

# auth's password policy (passwords.py), the one every form that sets a
# password follows. An auth older than it, which a product may still pin,
# has no such module, and then the sign-up keeps its old rule (at least 8
# characters, asked once) instead of stopping the product at start-up. An
# ImportError (no module, or one without these names) and an AttributeError
# (a module that fails as it loads) both count as that older auth.
try:
    from splent_io.splent_feature_auth.passwords import (
        PasswordPolicy,
        confirmation_required,
    )
except (ImportError, AttributeError):

    class PasswordPolicy:
        """The old fixed rule, for an auth that has no policy to ask."""

        def __init__(self, repeats: str | None = None):
            self.repeats = repeats

        def __call__(self, form, field):
            # Only the first box is checked: without the policy the form
            # asks once and drops the second (see confirmation_required).
            if self.repeats is not None:
                return
            if len(field.data or "") < FALLBACK_MIN_PASSWORD_LENGTH:
                raise ValidationError(
                    _(
                        "The password needs at least %(count)d characters.",
                        count=FALLBACK_MIN_PASSWORD_LENGTH,
                    )
                )

    def confirmation_required() -> bool:
        """Never with an older auth, which has no AUTH_PASSWORD_CONFIRM."""
        return False


#: Where the form's own fields sit. A registered field with a lower order
#: comes before them (a name usually does), one with a higher order after.
EMAIL_ORDER = 100
PASSWORD_ORDER = 200
#: Where a registered field goes when it does not say: after the password.
DEFAULT_FIELD_ORDER = 300

# Names a registered field must never take. role and active decide who the
# account is and whether it opens, and that is never the visitor's choice (a
# "your role in the group" box would otherwise mint an admin, or skip the
# e-mail confirmation). user and sender are the user-registered signal's own
# arguments.
RESERVED_FIELD_NAMES = frozenset({"role", "active", "user", "sender"})

# The attributes a bound form sets on itself, which a field of the same
# name would overwrite.
_FORM_INSTANCE_ATTRIBUTES = frozenset({"meta", "form_errors"})


class SignupForm(FlaskForm):
    """What opening an account takes: an address and a password.

    It used to ask for a name and a surname as well, which nothing stored:
    the account has no such columns and no installed feature kept them. A
    feature that does keep a profile registers its own fields (see
    register_signup_field), and the signup passes them on to the
    user-registered signal (see routes.py).
    """

    # Lazy, so each request renders the labels in its own language rather
    # than the one active when the module was imported.
    email = StringField(_l("Email"), validators=[DataRequired(), Email()])
    # The product's password policy, the one every other form that sets a
    # password follows (auth's AUTH_PASSWORD_MIN_LENGTH, from 8 to 128), or
    # the fixed 8 with an auth that has none (see the import above).
    password = PasswordField(
        _l("Password"), validators=[DataRequired(), PasswordPolicy()]
    )
    # Asked only when the product sets AUTH_PASSWORD_CONFIRM, see __init__.
    confirm_password = PasswordField(
        _l("Repeat the password"), validators=[PasswordPolicy(repeats="password")]
    )
    # Where the visitor was heading, carried in the form so that a refused
    # attempt, which posts back, does not lose it. Only a path on this site
    # is ever followed (see routes.py).
    next = HiddenField()
    submit = SubmitField(_l("Create account"))

    # Where each field is drawn. A field missing here (one a subclass adds)
    # goes where a registered field without an order would.
    _field_order = {
        "email": EMAIL_ORDER,
        "password": PASSWORD_ORDER,
        "confirm_password": PASSWORD_ORDER,
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Decided per form, at request time, so the value the product
        # configured is the one obeyed.
        if not confirmation_required():
            del self.confirm_password

    def __iter__(self):
        """The fields in the order they are drawn.

        Lower order first. Fields with the same order keep the order they
        were created in, so the second password box follows the first.
        """
        order = type(self)._field_order
        return iter(
            sorted(
                super().__iter__(),
                key=lambda field: order.get(field.short_name, DEFAULT_FIELD_ORDER),
            )
        )


# name -> (order, unbound field), filled by other features as they load.
# Module level, like the template hook slots, and read-only once the
# product has started.
_registered: dict[str, tuple[int, object]] = {}

# The last form class built, with the registry it was built from, so a
# request reuses it instead of building a class per request.
_built: tuple[tuple, type] | None = None


def register_signup_field(name: str, field, *, order: int = DEFAULT_FIELD_ORDER):
    """Ask for one more thing on the sign-up form.

    ``field`` is an unbound WTForms field, such as
    ``StringField(_l("Name"), validators=[DataRequired()])``, and its
    validators run with the form's. ``order`` places it: the address sits at
    EMAIL_ORDER (100) and the password at PASSWORD_ORDER (200), and a field
    goes after them unless it says otherwise. Its value is passed on to the
    user-registered signal under ``name``.

    Registering a name again replaces the earlier field, so a product that
    builds its app more than once (the tests do) does not end up with two.

    Raises
    ------
    TypeError
        When ``field`` is not an unbound field.
    ValueError
        When ``name`` is not a usable field name, or is one the form or the
        signal already uses.
    """
    if not hasattr(field, "_formfield"):
        raise TypeError(
            f"register_signup_field({name!r}) needs an unbound field, such as "
            "StringField(...), not an instance of one."
        )
    if not isinstance(name, str) or not name.isidentifier() or name.startswith("_"):
        raise ValueError(
            f"{name!r} cannot name a sign-up field. Use a Python identifier "
            "that does not start with an underscore."
        )
    if name in SignupForm._field_order or name in ("next", "submit", "csrf_token"):
        raise ValueError(f"{name!r} is a field of the sign-up form itself.")
    if name in RESERVED_FIELD_NAMES:
        raise ValueError(
            f"{name!r} cannot name a sign-up field. Role and active are never "
            "the visitor's to choose, and user and sender are the arguments "
            "of the user-registered signal."
        )
    if hasattr(FlaskForm, name) or name in _FORM_INSTANCE_ATTRIBUTES:
        raise ValueError(f"{name!r} would hide an attribute of the form.")
    _registered[name] = (order, field)


def remove_signup_field(name: str) -> None:
    """Stop asking for a field another feature registered. Nothing happens
    when no field has that name."""
    _registered.pop(name, None)


def signup_form_class() -> type[SignupForm]:
    """SignupForm plus the fields registered right now.

    Read when a form is needed rather than once at import, so a field that
    a feature registers after signup has loaded is asked for too, whatever
    the order the product loads its features in. The class is built once
    for each state of the registry and reused while the registry stays as
    it is, which once the product has started is for good.
    """
    global _built
    if not _registered:
        return SignupForm
    # The registry as it is now: every name with its order and the very
    # field object, so registering a name again builds a new class.
    snapshot = tuple(
        (name, order, field) for name, (order, field) in _registered.items()
    )
    built = _built
    if built is not None and built[0] == snapshot:
        return built[1]
    attributes = {name: field for name, _order, field in snapshot}
    attributes["_field_order"] = {
        **SignupForm._field_order,
        **{name: order for name, order, _field in snapshot},
    }
    form_class = type(SignupForm.__name__, (SignupForm,), attributes)
    _built = (snapshot, form_class)
    return form_class


def signup_form(*args, **kwargs) -> SignupForm:
    """A sign-up form for this request, with every registered field."""
    return signup_form_class()(*args, **kwargs)

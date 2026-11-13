"""The form says which fields have to be filled in before the first one."""

from wtforms import StringField
from wtforms.validators import DataRequired, Optional

from splent_io.splent_feature_signup.forms import register_signup_field


def _page(test_client):
    return test_client.get("/signup/").get_data(as_text=True)


def test_one_line_when_every_field_is_required(test_client):
    html = _page(test_client)
    assert "All fields are required." in html
    assert 'class="form-required"' not in html


def test_an_asterisk_on_each_required_field_when_some_are_optional(test_client):
    register_signup_field(
        "nickname", StringField("Nickname", validators=[Optional()]), order=10
    )
    register_signup_field(
        "name", StringField("Name", validators=[DataRequired()]), order=20
    )

    html = _page(test_client)

    assert "Fields marked with * are required." in html
    assert "All fields are required." not in html
    name = html.index('for="name"')
    nickname = html.index('for="nickname"')
    assert 'class="form-required"' in html[name : html.index("</label>", name)]
    assert (
        'class="form-required"' not in html[nickname : html.index("</label>", nickname)]
    )

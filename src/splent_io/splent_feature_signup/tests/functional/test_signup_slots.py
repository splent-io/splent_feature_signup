"""The sign-up page has room for what other features add to it.

A captcha widget and the buttons of external sign-in providers had no slot
on the page, so a product that wanted them overrode the whole template, and
the captcha that checked its answer on every sign-up drew its widget in a
slot only that override opened.
"""

from splent_framework.hooks.template_hooks import register_template_hook


def _widget():
    return '<div class="captcha-widget"><input name="captcha-answer"></div>'


def _provider():
    return '<a class="provider" href="/provider/login">Provider</a>'


def _page(test_client):
    return test_client.get("/signup/").get_data(as_text=True)


def _end_of_the_form(html):
    """Where the sign-up form closes. The shell may hold forms of its own
    (a search box), so it is the first closing tag after the button."""
    return html.index("</form>", html.index('name="submit"'))


def test_a_widget_renders_inside_the_form_above_the_button(test_client):
    register_template_hook("signup.form_fields", _widget)

    html = _page(test_client)

    assert 'class="captcha-widget"' in html
    assert html.index('name="password"') < html.index('class="captcha-widget"')
    assert html.index('class="captcha-widget"') < html.index('name="submit"')
    assert html.index('class="captcha-widget"') < _end_of_the_form(html)


def test_providers_render_before_the_form(test_client):
    # The quick way in, first, then the form with an address (UXA-47).
    register_template_hook("signup.providers", _provider)

    html = _page(test_client)

    assert 'class="provider"' in html
    assert "signup-providers" in html
    assert html.index('class="provider"') < html.index('name="submit"')
    assert "Or sign up with your email address." in html


def test_without_providers_there_is_no_empty_block(test_client):
    html = _page(test_client)

    assert "signup-providers" not in html
    assert "Or sign up with your email address." not in html


def test_a_provider_that_renders_nothing_leaves_no_block(test_client):
    """A provider that is installed but not configured declines with ""."""
    register_template_hook("signup.providers", lambda: "")
    register_template_hook("signup.providers", lambda: None)

    html = _page(test_client)

    assert "signup-providers" not in html


def test_slot_callbacks_render_in_their_order(test_client):
    register_template_hook(
        "signup.providers", lambda: '<a class="second"></a>', order=20
    )
    register_template_hook(
        "signup.providers", lambda: '<a class="first"></a>', order=10
    )

    html = _page(test_client)

    assert html.index('class="first"') < html.index('class="second"')

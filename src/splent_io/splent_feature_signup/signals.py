"""Signals emitted by the signup feature.

``signup-submitting``
    Sent when a sign-up form is valid and before the account is created,
    with ``form`` (the posted ``request.form``) and ``remoteip`` (the
    visitor's address). Any listener that returns False refuses the sign-up,
    and the form comes back with a generic error and no account is made.
    signup knows nothing about captchas or spam filters: they listen here,
    as they listen to contact's ``contact-submitting`` and comments'
    ``comment-submitting``::

        @connect_signal("signup-submitting", "splent_feature_mycaptcha")
        def check_the_answer(sender, form=None, remoteip=None, **kwargs):
            return MyCaptchaService().verify(form.get("my-captcha"), remoteip)

    A listener draws its widget in the ``signup.form_fields`` slot of the
    sign-up page.

Once the account exists, auth's ``user-registered`` follows, with the
values of the fields other features registered on the form.
"""

from splent_framework.signals.signal_utils import define_signal

signup_submitting = define_signal("signup-submitting", "splent_feature_signup")

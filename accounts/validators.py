from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _


class FourDigitPasswordValidator:
    def validate(self, password, user=None):
        if not (password.isdigit() and len(password) == 4):
            raise ValidationError(
                _('يجب أن تكون كلمة المرور 4 أرقام فقط.'),
                code='password_not_four_digits',
            )

    def get_help_text(self):
        return _('كلمة المرور يجب أن تكون 4 أرقام فقط.')

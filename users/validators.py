import re

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from urllib.parse import urlparse

PHONE_RE = re.compile(r"^(?:\+7|8)\d{10}$")


def validate_phone(value):
    """Телефон только в форматах 8XXXXXXXXXX или +7XXXXXXXXXX."""
    if not PHONE_RE.fullmatch(value):
        raise ValidationError(
            "Номер телефона должен быть в формате 8XXXXXXXXXX или +7XXXXXXXXXX"
        )


def normalize_phone(value):
    """Приводит номер к единому формату +7XXXXXXXXXX (8... -> +7...)."""
    if re.fullmatch(r"8\d{10}", value):
        return "+7" + value[1:]
    return value


def validate_github_url(value):
    """Ссылка должна быть валидным URL и вести на GitHub."""
    if not value:
        return
    try:
        URLValidator()(value)
    except ValidationError:
        raise ValidationError("Введите корректную ссылку, например https://github.com/username")
    host = (urlparse(value).hostname or "").lower()
    if not (
        host == "github.com"
        or host == "www.github.com"
        or host.endswith(".github.com")
        or host.endswith(".github.io")
    ):
        raise ValidationError("Ссылка должна вести на GitHub")

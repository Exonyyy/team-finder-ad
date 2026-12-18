import io
import random
import uuid
from pathlib import Path

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.files.base import ContentFile
from django.db import models
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent.parent

FONT_PATH = BASE_DIR / "static" / "fonts" / "Neue_Haas_Grotesk_Display_Pro_75_Bold.otf"
AVATAR_SIZE = 256
# Пастельные оттенки: буква на таком фоне хорошо видна и не режет глаз
AVATAR_COLORS = [
    "#AED9E0", "#F9CDAD", "#C7E5C0", "#E5C0D9", "#C0CDE5",
    "#EDE3B0", "#D8C0E5", "#BFD8D2", "#E5C7C0", "#CBD3E0",
]


class Skill(models.Model):
    """Навык, которым может владеть пользователь."""

    name = models.CharField("Название навыка", max_length=124, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class UserManager(BaseUserManager):
    """Менеджер пользователя, идентифицируемого по email."""

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("У пользователя должен быть указан email")
        user = self.model(email=self.normalize_email(email), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Суперпользователь должен иметь is_staff=True")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Суперпользователь должен иметь is_superuser=True")
        return self.create_user(email, password, **extra_fields)


def generate_avatar(name):
    """Рисует первую букву имени на однотонном пастельном фоне.

    Возвращает пару (имя файла, ContentFile) для сохранения в ImageField.
    Каталог подставит upload_to поля, поэтому имя файла — без пути.
    """
    image = Image.new("RGB", (AVATAR_SIZE, AVATAR_SIZE), random.choice(AVATAR_COLORS))
    draw = ImageDraw.Draw(image)
    letter = name.strip().upper()[:1] or "?"
    if FONT_PATH.exists():
        font = ImageFont.truetype(str(FONT_PATH), size=160)
    else:
        font = ImageFont.load_default()
    left, top, right, bottom = draw.textbbox((0, 0), letter, font=font)
    position = (
        (AVATAR_SIZE - (right - left)) / 2 - left,
        (AVATAR_SIZE - (bottom - top)) / 2 - top,
    )
    draw.text(position, letter, fill="#333333", font=font)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    filename = f"avatar_{uuid.uuid4().hex}.png"
    return filename, ContentFile(buffer.getvalue())


class User(AbstractBaseUser, PermissionsMixin):
    """Пользователь платформы, вход по email."""

    email = models.EmailField("Email", unique=True)
    name = models.CharField("Имя", max_length=124)
    surname = models.CharField("Фамилия", max_length=124)
    avatar = models.ImageField("Аватарка", upload_to="avatars/")
    phone = models.CharField("Номер телефона", max_length=12, blank=True)
    github_url = models.URLField("Ссылка на Github", blank=True)
    about = models.TextField("Описание профиля", max_length=256, blank=True)
    skills = models.ManyToManyField(
        Skill,
        verbose_name="Навыки",
        blank=True,
        related_name="users",
    )
    is_active = models.BooleanField("Активный пользователь", default=True)
    is_staff = models.BooleanField("Администратор", default=False)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name", "surname"]

    class Meta:
        ordering = ["-id"]

    def __str__(self):
        return f"{self.surname} {self.name}"

    def save(self, *args, **kwargs):
        # При первом сохранении генерируем аватарку с первой буквой имени
        if not self.avatar:
            filename, avatar_file = generate_avatar(self.name)
            self.avatar.save(filename, avatar_file, save=False)
        super().save(*args, **kwargs)

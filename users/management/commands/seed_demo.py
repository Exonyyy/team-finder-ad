"""Наполнение базы демонстрационными данными: python manage.py seed_demo"""
import random
import uuid
import io

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from PIL import Image, ImageDraw, ImageFont

from projects.models import Project
from users.models import Skill, User

SKILLS = [
    "Python", "Django", "JavaScript", "React", "PostgreSQL",
    "Docker", "Figma", "Git", "Vue", "Redis",
]

USERS = [
    ("maria@yandex.ru", "Мария", "Иванова", "password", ["Python", "Django", "PostgreSQL"]),
    ("petya@yandex.ru", "Пётр", "Петров", "qwerty123", ["JavaScript", "React", "Git"]),
    ("olga@yandex.ru", "Ольга", "Кузнецова", "qwerty123", ["Figma", "React"]),
    ("ivan@yandex.ru", "Иван", "Сидоров", "qwerty123", ["Python", "Git", "Docker"]),
    ("anna@yandex.ru", "Анна", "Смирнова", "qwerty123", ["Django", "Vue", "Python"]),
]

PROJECTS = [
    ("Клон Trello", "Делаем канбан-доску на Django + React. Ищем фронтендера и дизайнера.", "maria@yandex.ru", ["Python", "Django"]),
    ("Telegram-бот для учёта", "Бот для личных финансов с Postgres и аналитикой трат.", "petya@yandex.ru", ["Python", "PostgreSQL"]),
    ("Сайт-визитка на Django", "Одностраничник с формой обратной связи и админкой.", "ivan@yandex.ru", ["Django", "Git"]),
    ("Маркетплейс мастер-классов", "Каталог курсов, запись, отзывы. Нужен верстальщик.", "olga@yandex.ru", ["JavaScript", "Vue"]),
    ("Трекер привычек", "PWA-приложение со статистикой и напоминаниями.", "anna@yandex.ru", ["Vue", "Figma"]),
]

DEMO_COLORS = ["#AED9E0", "#F9CDAD", "#C7E5C0", "#E5C0D9", "#C0CDE5"]


def make_avatar(name):
    """Мини-версия генератора аватарок для сидера."""
    image = Image.new("RGB", (256, 256), random.choice(DEMO_COLORS))
    draw = ImageDraw.Draw(image)
    letter = name.strip().upper()[:1] or "?"
    for font_path in (
        "/System/Library/Fonts/Helvetica.ttc",          # macOS
        "/System/Library/Fonts/Supplemental/Arial.ttf",  # macOS
        "C:/Windows/Fonts/arialbd.ttf",                  # Windows
    ):
        try:
            font = ImageFont.truetype(font_path, size=160)
            break
        except OSError:
            font = ImageFont.load_default()
    left, top, right, bottom = draw.textbbox((0, 0), letter, font=font)
    draw.text(((256 - (right - left)) / 2 - left, (256 - (bottom - top)) / 2 - top),
              letter, fill="#333333", font=font)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue())


class Command(BaseCommand):
    help = "Наполняет базу демонстрационными данными (идемпотентно)"

    def handle(self, *args, **options):
        skills = {}
        for name in SKILLS:
            skill, _ = Skill.objects.get_or_create(name=name)
            skills[name] = skill

        users = {}
        for email, name, surname, password, skill_names in USERS:
            user, created = User.objects.get_or_create(email=email)
            if created:
                user.name, user.surname = name, surname
                user.set_password(password)
                user.avatar.save(f"avatar_{uuid.uuid4().hex}.png", make_avatar(name), save=False)
            user.save()
            user.skills.set([skills[s] for s in skill_names])
            users[email] = user
            self.stdout.write(f"  user {email} {'created' if created else 'updated'}")

        for name, description, owner_email, skill_names in PROJECTS:
            owner = users[owner_email]
            project, created = Project.objects.get_or_create(
                name=name,
                defaults={"description": description, "owner": owner, "status": "open"},
            )
            if created:
                project.participants.add(owner)

        # Межпроектные участия для живого вида списков
        maria = users["maria@yandex.ru"]
        ivan = users["ivan@yandex.ru"]
        trello = Project.objects.filter(name="Клон Trello").first()
        bot = Project.objects.filter(name="Telegram-бот для учёта").first()
        if trello and ivan not in trello.participants.all():
            trello.participants.add(ivan)
        if bot and maria not in bot.participants.all():
            bot.participants.add(maria)

        self.stdout.write(self.style.SUCCESS(
            f"Готово: {User.objects.count()} польз., {Skill.objects.count()} навыков, "
            f"{Project.objects.count()} проектов"
        ))

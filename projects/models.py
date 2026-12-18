from django.conf import settings
from django.db import models


class Project(models.Model):
    """Pet-проект, для которого автор ищет команду."""

    STATUS_OPEN = "open"
    STATUS_CLOSED = "closed"
    STATUS_CHOICES = [
        (STATUS_OPEN, "Open"),
        (STATUS_CLOSED, "Closed"),
    ]

    name = models.CharField("Название проекта", max_length=200)
    description = models.TextField("Описание проекта", blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="owned_projects",
        verbose_name="Автор проекта",
    )
    created_at = models.DateField("Дата создания", auto_now_add=True)
    github_url = models.URLField("Ссылка на Github", blank=True)
    status = models.CharField(
        "Статус проекта",
        max_length=6,
        choices=STATUS_CHOICES,
        default=STATUS_OPEN,
    )
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="participated_projects",
        blank=True,
        verbose_name="Участники проекта",
    )

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return self.name

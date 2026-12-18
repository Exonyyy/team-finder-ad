from django import forms

from projects.models import Project
from users.validators import validate_github_url


class ProjectForm(forms.ModelForm):
    """Общая форма создания и редактирования проекта."""

    github_url = forms.URLField(
        label="Ссылка на Github",
        required=False,
        validators=[validate_github_url],
    )

    class Meta:
        model = Project
        fields = ["name", "description", "github_url", "status"]
        labels = {
            "name": "Название проекта",
            "description": "Описание проекта",
            "github_url": "Ссылка на Github",
            "status": "Статус проекта",
        }
        widgets = {
            "description": forms.Textarea(attrs={"rows": 6}),
        }

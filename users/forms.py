from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password

from .models import User
from .validators import normalize_phone, validate_github_url, validate_phone


class RegisterForm(forms.Form):
    """Форма регистрации: имя, фамилия, email и пароль."""

    name = forms.CharField(label="Имя", max_length=124)
    surname = forms.CharField(label="Фамилия", max_length=124)
    email = forms.EmailField(label="Email")
    password = forms.CharField(label="Пароль", widget=forms.PasswordInput)

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Пользователь с таким email уже зарегистрирован")
        return email

    def clean_password(self):
        password = self.cleaned_data["password"]
        if password:
            validate_password(password)
        return password

    def save(self):
        return User.objects.create_user(
            email=self.cleaned_data["email"],
            password=self.cleaned_data["password"],
            name=self.cleaned_data["name"],
            surname=self.cleaned_data["surname"],
        )


class LoginForm(forms.Form):
    """Форма входа по email и паролю."""

    email = forms.EmailField(label="Email")
    password = forms.CharField(label="Пароль", widget=forms.PasswordInput)

    def get_user(self, request):
        email = self.cleaned_data.get("email", "").lower()
        password = self.cleaned_data.get("password", "")
        return authenticate(request, email=email, password=password)


class EditProfileForm(forms.ModelForm):
    """Редактирование профиля: личные данные, аватар, контакты."""

    phone = forms.CharField(
        label="Номер телефона",
        max_length=12,
        validators=[validate_phone],
        help_text="Формат: 8XXXXXXXXXX или +7XXXXXXXXXX",
    )
    github_url = forms.URLField(
        label="Ссылка на Github",
        required=False,
        validators=[validate_github_url],
    )

    class Meta:
        model = User
        fields = ["name", "surname", "avatar", "about", "phone", "github_url"]
        labels = {
            "name": "Имя",
            "surname": "Фамилия",
            "avatar": "Аватарка",
            "about": "О себе",
            "github_url": "Ссылка на Github",
        }
        widgets = {
            "about": forms.Textarea(attrs={"rows": 4}),
        }

    def clean_phone(self):
        phone = normalize_phone(self.cleaned_data.get("phone", ""))
        if phone:
            taken = User.objects.exclude(pk=self.instance.pk).filter(phone=phone).exists()
            if taken:
                raise forms.ValidationError(
                    "Пользователь с таким номером телефона уже зарегистрирован"
                )
        return phone

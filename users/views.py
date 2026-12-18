import json
from urllib.parse import quote

from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from .forms import EditProfileForm, LoginForm, RegisterForm
from .models import Skill, User

HOME_URL = "/projects/list/"

# Число карточек на одной странице списков
PAGE_SIZE = 12


def register(request):
    """Регистрация нового аккаунта."""
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect(HOME_URL)
    else:
        form = RegisterForm()
    return render(request, "users/register.html", {"form": form})


def login_view(request):
    """Вход по email и паролю."""
    if request.method == "POST":
        form = LoginForm(request.POST)
        if form.is_valid():
            user = form.get_user(request)
            if user is not None:
                login(request, user)
                return redirect(HOME_URL)
            form.add_error(None, "Неверный имейл или пароль")
    else:
        form = LoginForm()
    return render(request, "users/login.html", {"form": form})


def logout_view(request):
    """Выход из аккаунта."""
    logout(request)
    return redirect(HOME_URL)


@require_GET
def users_list(request):
    """Список пользователей с фильтрацией по навыку (?skill=<название>)."""
    queryset = User.objects.all()

    active_skill = request.GET.get("skill", "").strip()
    if active_skill:
        queryset = queryset.filter(skills__name=active_skill).distinct()

    paginator = Paginator(queryset, PAGE_SIZE)
    page_obj = paginator.get_page(request.GET.get("page"))

    query_prefix = f"skill={quote(active_skill)}&" if active_skill else ""
    context = {
        "page_obj": page_obj,
        "all_skills": Skill.objects.all(),  # сортировка по алфавиту из Meta
        "active_skill": active_skill,
        "query_prefix": query_prefix,
    }
    return render(request, "users/participants.html", context)


@ensure_csrf_cookie
@require_GET
def user_details(request, pk):
    """Публичный профиль пользователя."""
    user_obj = get_object_or_404(User, pk=pk)
    return render(request, "users/user-details.html", {"user": user_obj})


@login_required
def edit_profile(request):
    """Редактирование собственного профиля."""
    if request.method == "POST":
        form = EditProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            return redirect("users:details", pk=request.user.pk)
    else:
        form = EditProfileForm(instance=request.user)
    return render(request, "users/edit_profile.html", {"form": form, "user": request.user})


@login_required
def change_password(request):
    """Смена пароля текущего пользователя."""
    if request.method == "POST":
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            form.save()
            update_session_auth_hash(request, form.user)
            return redirect("users:details", pk=request.user.pk)
    else:
        form = PasswordChangeForm(request.user)
    return render(request, "users/change_password.html", {"form": form})


@require_GET
def skills_autocomplete(request):
    """Автодополнение навыков: 10 первых по алфавиту, начинающихся с q."""
    query = request.GET.get("q", "")
    skills = (
        Skill.objects.filter(name__istartswith=query)
        .order_by("name")
        .values("id", "name")[:10]
    )
    return JsonResponse(list(skills), safe=False)


def _get_skill_payload(request):
    """Достаёт skill_id или name из тела запроса (JSON или form-encoded)."""
    try:
        data = json.loads(request.body.decode("utf-8") or "{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        data = request.POST.dict()
    return data.get("skill_id"), (data.get("name") or "").strip()


@require_POST
def add_skill(request, pk):
    """Добавление навыка в профиль (только владелец страницы)."""
    if not request.user.is_authenticated:
        return JsonResponse({"status": "error"}, status=403)
    if request.user.pk != pk:
        return JsonResponse({"status": "error"}, status=403)

    user_obj = get_object_or_404(User, pk=pk)
    skill_id, name = _get_skill_payload(request)

    created = False
    if skill_id is not None:
        skill = get_object_or_404(Skill, pk=skill_id)
    elif name:
        skill, created = Skill.objects.get_or_create(
            name__iexact=name, defaults={"name": name}
        )
    else:
        return JsonResponse({"status": "error"}, status=400)

    added = not user_obj.skills.filter(pk=skill.pk).exists()
    if added:
        user_obj.skills.add(skill)
    return JsonResponse(
        {
            "id": skill.pk,
            "name": skill.name,
            "skill_id": skill.pk,
            "created": created,
            "added": added,
        }
    )


@require_POST
def remove_skill(request, pk, skill_id):
    """Удаление навыка из профиля (только владелец страницы)."""
    if not request.user.is_authenticated:
        return JsonResponse({"status": "error"}, status=403)
    if request.user.pk != pk:
        return JsonResponse({"status": "error"}, status=403)

    user_obj = get_object_or_404(User, pk=pk)
    skill = get_object_or_404(Skill, pk=skill_id)
    if user_obj.skills.filter(pk=skill.pk).exists():
        user_obj.skills.remove(skill)
    return JsonResponse({"status": "ok"})

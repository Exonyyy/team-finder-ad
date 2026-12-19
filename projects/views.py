from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ProjectForm
from .models import Project

HOME_URL = "/projects/list/"
LOGIN_URL = "/users/login/"

PAGE_SIZE = 12


def complete_project(request, pk):
    """Завершение проекта: доступно только автору открытого проекта."""
    if request.method != "POST":
        return JsonResponse({"status": "error"}, status=405)
    project = get_object_or_404(Project, pk=pk)
    if not request.user.is_authenticated or project.owner != request.user:
        return JsonResponse({"status": "error"}, status=403)
    if project.status != Project.STATUS_OPEN:
        return JsonResponse({"status": "error"}, status=400)
    project.status = Project.STATUS_CLOSED
    project.save(update_fields=["status"])
    return JsonResponse({"status": "ok", "project_status": Project.STATUS_CLOSED})


def toggle_participate(request, pk):
    """Присоединение к проекту и отказ от участия для авторизованных пользователей."""
    if request.method != "POST":
        return JsonResponse({"status": "error"}, status=405)
    project = get_object_or_404(Project, pk=pk)
    if not request.user.is_authenticated:
        return JsonResponse({"status": "error"}, status=403)
    is_participant = project.participants.filter(pk=request.user.pk).exists()
    if is_participant:
        project.participants.remove(request.user)
    else:
        project.participants.add(request.user)
    return JsonResponse({"status": "ok", "participant": not is_participant})


def project_list(request):
    """Главная страница: все проекты от новых к старым, пагинация по 12."""
    queryset = Project.objects.all()
    paginator = Paginator(queryset, PAGE_SIZE)
    page_obj = paginator.get_page(request.GET.get("page"))
    context = {
        "page_obj": page_obj,
        "projects": page_obj.object_list,
        "query_prefix": "",
    }
    return render(request, "projects/project_list.html", context)


def project_details(request, pk):
    """Страница проекта с участниками и действиями по статусу/участию."""
    project = get_object_or_404(Project, pk=pk)
    return render(request, "projects/project-details.html", {"project": project})


def create_project(request):
    """Создание проекта; автор сразу становится участником."""
    if not request.user.is_authenticated:
        return redirect(LOGIN_URL)
    if request.method == "POST":
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.owner = request.user
            project.save()
            project.participants.add(request.user)
            return redirect("projects:details", pk=project.pk)
    else:
        form = ProjectForm()
    context = {"form": form, "is_edit": False}
    return render(request, "projects/create-project.html", context)


def edit_project(request, pk):
    """Редактирование проекта: доступно только его автору."""
    if not request.user.is_authenticated:
        return redirect(LOGIN_URL)
    project = get_object_or_404(Project, pk=pk)
    if project.owner != request.user:
        return redirect("projects:details", pk=project.pk)

    if request.method == "POST":
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            form.save()
            return redirect("projects:details", pk=project.pk)
    else:
        form = ProjectForm(instance=project)
    context = {"form": form, "is_edit": True, "project": project}
    return render(request, "projects/create-project.html", context)

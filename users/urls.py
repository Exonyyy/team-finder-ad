from django.urls import path

from . import views

app_name = "users"

urlpatterns = [
    path("register/", views.register, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("edit-profile/", views.edit_profile, name="edit_profile"),
    path("change-password/", views.change_password, name="change_password"),
    # Автодополнение навыков: /users/skills/?q=<подстрока>
    path("skills/", views.skills_autocomplete, name="skills_autocomplete"),
    path("list/", views.users_list, name="list"),
    path("<int:pk>/", views.user_details, name="details"),
    path("<int:pk>/skills/add/", views.add_skill, name="add_skill"),
    path("<int:pk>/skills/<int:skill_id>/remove/", views.remove_skill, name="remove_skill"),
]

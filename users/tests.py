import json

from django.test import TestCase

from .forms import EditProfileForm, RegisterForm
from .models import Skill, User


def make_user(email="user@example.com", name="Иван", surname="Иванов", **kwargs):
    return User.objects.create_user(
        email=email, password="qwerty12345", name=name, surname=surname, **kwargs
    )


class UserModelTests(TestCase):
    def test_create_user_generates_avatar(self):
        user = make_user()
        self.assertTrue(user.avatar.name.startswith("avatars/avatar_"))
        self.assertTrue(user.avatar.storage.exists(user.avatar.name))

    def test_email_is_username_field(self):
        self.assertEqual(User.USERNAME_FIELD, "email")

    def test_create_user_without_email_fails(self):
        with self.assertRaises(ValueError):
            User.objects.create_user(email="", password="x", name="A", surname="B")


class RegisterTests(TestCase):
    def test_register_creates_user_and_logs_in(self):
        response = self.client.post(
            "/users/register/",
            {"name": "Анна", "surname": "Смирнова", "email": "anna@example.com", "password": "strongpass123"},
        )
        self.assertRedirects(response, "/projects/list/", fetch_redirect_response=False)
        user = User.objects.get(email="anna@example.com")
        self.assertEqual(user.name, "Анна")
        self.assertTrue(user.avatar)
        # после регистрации пользователь сразу авторизован
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_register_duplicate_email_rejected(self):
        make_user(email="dup@example.com")
        form = RegisterForm({"name": "A", "surname": "B", "email": "dup@example.com", "password": "pass12345"})
        self.assertFalse(form.is_valid())
        self.assertIn("__all__" if form.non_field_errors() else "email", form.errors)


class LoginLogoutTests(TestCase):
    def setUp(self):
        self.user = make_user(email="login@example.com")

    def test_wrong_password_shows_form_error(self):
        response = self.client.post("/users/login/", {"email": "login@example.com", "password": "bad"})
        self.assertContains(response, "Неверный имейл или пароль")

    def test_login_by_email_works(self):
        response = self.client.post("/users/login/", {"email": "login@example.com", "password": "qwerty12345"})
        self.assertRedirects(response, "/projects/list/", fetch_redirect_response=False)

    def test_logout_redirects_home(self):
        self.client.force_login(self.user)
        response = self.client.get("/users/logout/")
        self.assertRedirects(response, "/projects/list/", fetch_redirect_response=False)


class EditProfileTests(TestCase):
    def setUp(self):
        self.user = make_user()

    def test_phone_normalized_and_saved(self):
        form = EditProfileForm(
            {"name": "Иван", "surname": "Иванов", "phone": "89991234567", "about": "", "github_url": ""},
            instance=self.user,
        )
        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()
        self.assertEqual(user.phone, "+79991234567")

    def test_bad_phone_rejected(self):
        form = EditProfileForm(
            {"name": "Иван", "surname": "Иванов", "phone": "12345", "about": "", "github_url": ""},
            instance=self.user,
        )
        self.assertFalse(form.is_valid())
        self.assertIn("phone", form.errors)

    def test_duplicate_phone_across_formats_rejected(self):
        other = make_user(email="other@example.com")
        other.phone = "+79991234567"
        other.save()
        form = EditProfileForm(
            {"name": "Иван", "surname": "Иванов", "phone": "89991234567", "about": "", "github_url": ""},
            instance=self.user,
        )
        self.assertFalse(form.is_valid())
        self.assertIn("phone", form.errors)

    def test_non_github_url_rejected(self):
        form = EditProfileForm(
            {"name": "Иван", "surname": "Иванов", "phone": "+79991234567", "about": "", "github_url": "https://gitlab.com/a"},
            instance=self.user,
        )
        self.assertFalse(form.is_valid())
        self.assertIn("github_url", form.errors)

    def test_github_url_accepted(self):
        form = EditProfileForm(
            {"name": "Иван", "surname": "Иванов", "phone": "+79991234567", "about": "", "github_url": "https://github.com/octocat"},
            instance=self.user,
        )
        self.assertTrue(form.is_valid(), form.errors)


class UsersListTests(TestCase):
    def test_users_sorted_newest_first(self):
        make_user(email="first@example.com")
        make_user(email="second@example.com")
        response = self.client.get("/users/list/")
        participants = list(response.context["page_obj"].object_list)
        self.assertEqual(participants[0].email, "second@example.com")
        self.assertEqual(participants[-1].email, "first@example.com")

    def test_skill_filter(self):
        python = Skill.objects.create(name="Python")
        owner = make_user(email="skilled@example.com")
        owner.skills.add(python)
        make_user(email="plain@example.com")
        response = self.client.get("/users/list/?skill=Python")
        emails = {u.email for u in response.context["page_obj"].object_list}
        self.assertEqual(emails, {"skilled@example.com"})
        self.assertEqual(response.context["active_skill"], "Python")
        self.assertEqual(list(response.context["all_skills"]), [python])


class SkillEndpointsTests(TestCase):
    def setUp(self):
        self.owner = make_user(email="owner@example.com")
        self.stranger = make_user(email="stranger@example.com")
        self.python = Skill.objects.create(name="Python")

    def _add(self, client, pk, payload):
        return client.post(
            f"/users/{pk}/skills/add/",
            data=json.dumps(payload),
            content_type="application/json",
        )

    def test_autocomplete_uses_orm_and_alphabet(self):
        Skill.objects.create(name="JavaScript")
        for i in range(12):
            Skill.objects.create(name=f"Py{i:02d}")
        response = self.client.get("/users/skills/?q=py")
        data = response.json()
        self.assertEqual(len(data), 10)
        names = [item["name"] for item in data]
        self.assertEqual(names, sorted(names))

    def test_add_existing_skill_by_id(self):
        self.client.force_login(self.owner)
        response = self._add(self.client, self.owner.pk, {"skill_id": self.python.pk})
        data = response.json()
        self.assertEqual(data["id"], self.python.pk)
        self.assertFalse(data["created"])
        self.assertTrue(data["added"])

    def test_add_new_skill_by_name(self):
        self.client.force_login(self.owner)
        response = self._add(self.client, self.owner.pk, {"name": "Django"})
        data = response.json()
        self.assertTrue(data["created"])
        self.assertTrue(Skill.objects.filter(name="Django").exists())

    def test_add_duplicate_skill_reports_not_added(self):
        self.owner.skills.add(self.python)
        self.client.force_login(self.owner)
        data = self._add(self.client, self.owner.pk, {"skill_id": self.python.pk}).json()
        self.assertFalse(data["added"])

    def test_only_owner_can_add(self):
        self.client.force_login(self.stranger)
        response = self._add(self.client, self.owner.pk, {"skill_id": self.python.pk})
        self.assertEqual(response.status_code, 403)
        response = self._add(self.client, self.owner.pk, {"skill_id": self.python.pk})
        self.assertEqual(self.owner.skills.count(), 0)

    def test_remove_skill_keeps_skill_in_db(self):
        self.owner.skills.add(self.python)
        self.client.force_login(self.owner)
        response = self.client.post(f"/users/{self.owner.pk}/skills/{self.python.pk}/remove/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.owner.skills.count(), 0)
        self.assertTrue(Skill.objects.filter(pk=self.python.pk).exists())

    def test_only_owner_can_remove(self):
        self.owner.skills.add(self.python)
        self.client.force_login(self.stranger)
        response = self.client.post(f"/users/{self.owner.pk}/skills/{self.python.pk}/remove/")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.owner.skills.count(), 1)

import json

from django.test import TestCase

from .models import Project
from users.models import User


def make_user(email):
    return User.objects.create_user(email=email, password="qwerty12345", name="Иван", surname="Иванов")


class ProjectListTests(TestCase):
    def test_sorted_newest_first_and_pagination(self):
        owner = make_user("owner@example.com")
        for i in range(15):
            Project.objects.create(name=f"Проект {i}", owner=owner)
        response = self.client.get("/projects/list/")
        page = list(response.context["page_obj"])
        self.assertEqual(len(page), 12)
        self.assertEqual(page[0].name, "Проект 14")
        self.assertTrue(response.context["projects"])
        page2 = self.client.get("/projects/list/?page=2").context["page_obj"]
        self.assertEqual(len(list(page2)), 3)

    def test_root_redirects_to_project_list(self):
        response = self.client.get("/")
        self.assertRedirects(response, "/projects/list/", fetch_redirect_response=False)


class CreateProjectTests(TestCase):
    def setUp(self):
        self.owner = make_user("owner@example.com")

    def test_create_sets_owner_and_participant(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            "/projects/create-project/",
            {"name": "Мой проект", "description": "Описание", "github_url": "", "status": "open"},
        )
        project = Project.objects.get(name="Мой проект")
        self.assertRedirects(response, f"/projects/{project.pk}/", fetch_redirect_response=False)
        self.assertEqual(project.owner, self.owner)
        self.assertIn(self.owner, project.participants.all())
        self.assertEqual(project.status, "open")

    def test_bad_github_url_rejected(self):
        self.client.force_login(self.owner)
        self.client.post(
            "/projects/create-project/",
            {"name": "X", "description": "", "github_url": "https://gitlab.com/x", "status": "open"},
        )
        self.assertFalse(Project.objects.filter(name="X").exists())

    def test_requires_login(self):
        response = self.client.get("/projects/create-project/")
        self.assertEqual(response.status_code, 302)


class EditProjectTests(TestCase):
    def setUp(self):
        self.owner = make_user("owner@example.com")
        self.project = Project.objects.create(name="Старый", owner=self.owner)

    def test_owner_can_edit(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            f"/projects/{self.project.pk}/edit/",
            {"name": "Новый", "description": "", "github_url": "", "status": "closed"},
        )
        self.assertRedirects(response, f"/projects/{self.project.pk}/", fetch_redirect_response=False)
        self.project.refresh_from_db()
        self.assertEqual(self.project.name, "Новый")
        self.assertEqual(self.project.status, "closed")

    def test_stranger_cannot_edit(self):
        stranger = make_user("stranger@example.com")
        self.client.force_login(stranger)
        response = self.client.post(
            f"/projects/{self.project.pk}/edit/",
            {"name": "Взлом", "description": "", "github_url": "", "status": "open"},
        )
        self.assertRedirects(response, f"/projects/{self.project.pk}/", fetch_redirect_response=False)
        self.project.refresh_from_db()
        self.assertEqual(self.project.name, "Старый")


class CompleteProjectTests(TestCase):
    def setUp(self):
        self.owner = make_user("owner@example.com")
        self.project = Project.objects.create(name="П", owner=self.owner)

    def test_owner_completes_open_project(self):
        self.client.force_login(self.owner)
        response = self.client.post(f"/projects/{self.project.pk}/complete/")
        data = response.json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["project_status"], "closed")
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, "closed")

    def test_anonymous_forbidden(self):
        response = self.client.post(f"/projects/{self.project.pk}/complete/")
        self.assertEqual(response.status_code, 403)

    def test_second_complete_returns_error(self):
        self.client.force_login(self.owner)
        self.client.post(f"/projects/{self.project.pk}/complete/")
        response = self.client.post(f"/projects/{self.project.pk}/complete/")
        self.assertEqual(response.status_code, 400)


class ToggleParticipateTests(TestCase):
    def setUp(self):
        self.owner = make_user("owner@example.com")
        self.member = make_user("member@example.com")
        self.project = Project.objects.create(name="П", owner=self.owner)

    def _toggle(self, client):
        return client.post(
            f"/projects/{self.project.pk}/toggle-participate/",
            data=json.dumps({}),
            content_type="application/json",
        )

    def test_join_and_leave(self):
        self.client.force_login(self.member)
        data = self._toggle(self.client).json()
        self.assertEqual(data, {"status": "ok", "participant": True})
        self.assertIn(self.member, self.project.participants.all())
        data = self._toggle(self.client).json()
        self.assertEqual(data["participant"], False)
        self.assertNotIn(self.member, self.project.participants.all())

    def test_anonymous_forbidden(self):
        response = self._toggle(self.client)
        self.assertEqual(response.status_code, 403)


class UserDetailsTests(TestCase):
    def test_user_page_shows_profile_and_projects(self):
        user = make_user("visible@example.com")
        Project.objects.create(name="Чей-то проект", owner=user)
        response = self.client.get(f"/users/{user.pk}/")
        self.assertContains(response, "Иван Иванов")
        self.assertContains(response, "Чей-то проект")

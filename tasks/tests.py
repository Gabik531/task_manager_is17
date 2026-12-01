from secrets import token_urlsafe

from django.contrib.auth import get_user_model
from django.test import TestCase

from .models import Task

User = get_user_model()


class TaskTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.alice = User.objects.create_user(username="alice")
        cls.bob = User.objects.create_user(username="bob")
        cls.own = Task.objects.create(owner=cls.alice, title="Личная задача")
        cls.other = Task.objects.create(owner=cls.bob, title="Чужая задача")

    def test_login_required(self):
        for url in ("/tasks/", "/tasks/new/"):
            with self.subTest(url=url):
                self.assertRedirects(
                    self.client.get(url), f"/users/login/?next={url}",
                )

    def test_list_filters_by_owner(self):
        self.client.force_login(self.alice)
        response = self.client.get("/tasks/")
        self.assertContains(response, self.own.title)
        self.assertNotContains(response, self.other.title)

    def test_create_assigns_owner(self):
        self.client.force_login(self.alice)
        response = self.client.post("/tasks/new/", {
            "title": "Новая", "priority": "high", "owner": self.bob.pk,
        })
        self.assertRedirects(response, "/tasks/")
        self.assertEqual(Task.objects.get(title="Новая").owner, self.alice)

    def test_foreign_task_is_inaccessible(self):
        self.client.force_login(self.alice)
        for action in ("edit", "delete", "toggle"):
            with self.subTest(action=action):
                url = f"/tasks/{self.other.pk}/{action}/"
                self.assertEqual(self.client.post(url).status_code, 404)
        self.other.refresh_from_db()
        self.assertFalse(self.other.completed)

    def test_missing_task_returns_404(self):
        self.client.force_login(self.alice)
        self.assertEqual(self.client.get("/tasks/999/edit/").status_code, 404)

    def test_toggle_only_via_post(self):
        self.client.force_login(self.alice)
        url = f"/tasks/{self.own.pk}/toggle/"
        self.assertEqual(self.client.get(url).status_code, 405)
        for state in (True, False):
            self.assertRedirects(self.client.post(url), "/tasks/")
            self.own.refresh_from_db()
            self.assertEqual(self.own.completed, state)

    def test_delete_requires_confirmation(self):
        self.client.force_login(self.alice)
        url = f"/tasks/{self.own.pk}/delete/"
        self.assertContains(self.client.get(url), "Подтвердить удаление")
        self.assertTrue(Task.objects.filter(pk=self.own.pk).exists())
        self.assertRedirects(self.client.post(url), "/tasks/")
        self.assertFalse(Task.objects.filter(pk=self.own.pk).exists())

    def test_edit_deadline_and_reject_invalid_deadline(self):
        self.client.force_login(self.alice)
        url = f"/tasks/{self.own.pk}/edit/"
        data = {"title": self.own.title, "priority": "high"}
        response = self.client.post(url, {**data, "due_date": "bad"})
        self.assertIn("due_date", response.context["form"].errors)
        response = self.client.post(
            url, {**data, "due_date": "2030-01-02T18:30"},
        )
        self.assertRedirects(response, "/tasks/")
        self.own.refresh_from_db()
        self.assertEqual(self.own.priority, "high")
        self.assertIsNotNone(self.own.due_date)

    def test_register_and_logout(self):
        password = token_urlsafe(24)
        response = self.client.post("/users/register/", {
            "username": "student",
            "password1": password,
            "password2": password,
        }, follow=True)
        self.assertContains(response, "student")
        self.assertIn("_auth_user_id", self.client.session)
        self.assertEqual(self.client.get("/users/logout/").status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)
        self.assertRedirects(self.client.post("/users/logout/"), "/")
        self.assertNotIn("_auth_user_id", self.client.session)

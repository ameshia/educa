import json
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse
from .models import Subject, Course, Module, Text, Content


class CourseWorkflowTests(TestCase):
    def setUp(self):
        users = get_user_model().objects
        self.teacher = users.create_user(username="fixture-teacher")
        self.teacher.user_permissions.add(*Permission.objects.filter(
            content_type__app_label="courses", codename__in=[
                "add_course", "change_course", "delete_course"]))
        self.other = users.create_user(username="fixture-other")
        self.student = users.create_user(username="fixture-student")
        self.subject = Subject.objects.create(title="Fixture subject", slug="fixture")
        self.course = Course.objects.create(owner=self.teacher, subject=self.subject,
            title="Fixture course", slug="fixture-course", overview="Overview")
        self.a = Module.objects.create(course=self.course, title="First", order=0)
        self.b = Module.objects.create(course=self.course, title="Second", order=1)
        self.client.force_login(self.teacher)

    def order(self, values):
        return self.client.post(reverse("module_order"), json.dumps(values),
                                content_type="application/json")

    def test_instructor_create_course(self):
        response = self.client.post(reverse("course_create"), {
            "subject": self.subject.pk, "title": "New fixture",
            "slug": "new-fixture", "overview": "Fictional overview"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Course.objects.get(slug="new-fixture").owner, self.teacher)

    def test_catalog_and_subject_navigation(self):
        self.assertContains(self.client.get(reverse("course_list")), self.course.title)
        self.assertContains(self.client.get(reverse("course_list_subject",
            args=[self.subject.slug])), self.course.title)
        self.assertContains(self.client.get(reverse("course_detail",
            args=[self.course.slug])), self.course.title)

    def test_create_lesson_enroll_and_read(self):
        result = self.client.post(reverse("module_content_create",
            args=[self.a.pk, "text"]), {"title": "Fixture lesson",
            "content": "Example learning material"})
        self.assertEqual(result.status_code, 302)
        self.assertEqual(self.a.contents.count(), 1)
        self.client.force_login(self.student)
        result = self.client.post(reverse("student_enroll_course"), {"course": self.course.pk})
        self.assertRedirects(result, reverse("student_course_detail", args=[self.course.pk]))
        self.assertContains(self.client.get(reverse("student_course_detail",
            args=[self.course.pk])), "Example learning material")

    def test_learner_cannot_create_course(self):
        self.client.force_login(self.student)
        response = self.client.post(reverse("course_create"), {
            "subject": self.subject.pk, "title": "Denied", "slug": "denied",
            "overview": "Fixture"})
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Course.objects.filter(slug="denied").exists())

    def test_other_user_cannot_manage_module(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse("module_content_list",
            args=[self.a.pk])).status_code, 404)

    def test_reorder_complete_group(self):
        self.assertEqual(self.order({self.a.pk: 1, self.b.pk: 0}).status_code, 200)
        self.a.refresh_from_db()
        self.b.refresh_from_db()
        self.assertEqual((self.a.order, self.b.order), (1, 0))

    def test_reorder_incomplete_group_rejected(self):
        self.assertEqual(self.order({self.a.pk: 0}).status_code, 400)

    def test_reorder_duplicate_positions_rejected(self):
        self.assertEqual(self.order({self.a.pk: 0, self.b.pk: 0}).status_code, 400)

    def test_reorder_foreign_items_rejected_without_changes(self):
        foreign = Course.objects.create(owner=self.other, subject=self.subject,
            title="Other fixture", slug="other-fixture")
        m = Module.objects.create(course=foreign, title="Other module", order=0)
        self.assertEqual(self.order({self.a.pk: 1, m.pk: 0}).status_code, 404)
        self.a.refresh_from_db()
        self.assertEqual(self.a.order, 0)

    def test_content_cannot_be_edited_through_other_module(self):
        item = Text.objects.create(owner=self.teacher, title="Fixture", content="Original")
        Content.objects.create(module=self.a, item=item, order=0)
        response = self.client.post(reverse("module_content_update",
            args=[self.b.pk, "text", item.pk]), {"title": "Changed", "content": "Changed"})
        self.assertEqual(response.status_code, 404)
        item.refresh_from_db()
        self.assertEqual(item.content, "Original")

    def test_learner_text_is_escaped(self):
        item = Text.objects.create(owner=self.teacher, title="Fixture",
            content="<script>fixture()</script>")
        Content.objects.create(module=self.a, item=item, order=0)
        self.course.students.add(self.student)
        self.client.force_login(self.student)
        response = self.client.get(reverse("student_course_detail", args=[self.course.pk]))
        self.assertContains(response, "&lt;script&gt;fixture()&lt;/script&gt;")
        self.assertNotContains(response, "<script>fixture()</script>")

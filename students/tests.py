from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from courses.models import Course, Subject

class LearnerIsolationTests(TestCase):
    def setUp(self):
        users = get_user_model().objects
        self.instructor = users.create_user(username="fixture-instructor")
        self.learner = users.create_user(username="fixture-learner")
        self.other = users.create_user(username="fixture-other")
        subject = Subject.objects.create(title="Fixture", slug="fixture")
        self.course = Course.objects.create(owner=self.instructor, subject=subject,
                                            title="Fixture course", slug="fixture-course")
        self.course.students.add(self.learner)

    def test_anonymous_lesson_redirects(self):
        response = self.client.get(reverse("student_course_detail", args=[self.course.pk]))
        self.assertEqual(response.status_code, 302)

    def test_other_learner_cannot_open_course(self):
        self.client.force_login(self.other)
        response = self.client.get(reverse("student_course_detail", args=[self.course.pk]))
        self.assertEqual(response.status_code, 404)

    def test_enrolled_learner_can_open_empty_course(self):
        self.client.force_login(self.learner)
        response = self.client.get(reverse("student_course_detail", args=[self.course.pk]))
        self.assertEqual(response.status_code, 200)

    def test_ordering_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.instructor)
        response = client.post(reverse("module_order"), data="{}", content_type="application/json")
        self.assertEqual(response.status_code, 403)

    def test_get_does_not_logout(self):
        self.client.force_login(self.learner)
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)

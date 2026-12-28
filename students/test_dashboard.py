from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.urls import reverse
from courses.models import Course, Subject

class DashboardTests(TestCase):
    def test_role_scoped_dashboard(self):
        U = get_user_model()
        teacher = U.objects.create_user(username='teacher')
        teacher.user_permissions.add(Permission.objects.get(content_type__app_label='courses', codename='add_course'))
        learner = U.objects.create_user(username='learner')
        other = U.objects.create_user(username='other')
        subject = Subject.objects.create(title='Fixture', slug='fixture')
        course = Course.objects.create(owner=teacher, subject=subject, title='Visible course', slug='visible')
        Course.objects.create(owner=other, subject=subject, title='Hidden course', slug='hidden')
        course.students.add(learner)
        url = reverse('dashboard')
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(teacher)
        response = self.client.get(url)
        self.assertContains(response, 'Visible course')
        self.assertNotContains(response, 'Hidden course')
        self.assertEqual(response.context['learner_count'], 1)
        self.client.force_login(learner)
        response = self.client.get(url)
        self.assertContains(response, 'Visible course')
        self.assertNotContains(response, 'Hidden course')
        self.assertNotContains(response, 'Create new course')
        self.assertNotContains(response, 'Enrolled learners')

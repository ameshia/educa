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


class MediaAccessTests(TestCase):
    def setUp(self):
        import tempfile
        from django.test import override_settings
        from django.core.files.uploadedfile import SimpleUploadedFile
        from .models import File
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        settings = override_settings(MEDIA_ROOT=self.directory.name)
        settings.enable()
        self.addCleanup(settings.disable)
        users = get_user_model().objects
        self.teacher = users.create_user(username="media-teacher")
        self.student = users.create_user(username="media-student")
        self.other = users.create_user(username="media-other")
        subject = Subject.objects.create(title="Media", slug="media")
        self.course = Course.objects.create(owner=self.teacher, subject=subject,
            title="Media fixture", slug="media-fixture")
        module = Module.objects.create(course=self.course, title="Files", order=0)
        self.item = File.objects.create(owner=self.teacher, title="Worksheet",
            file=SimpleUploadedFile("worksheet.txt", b"fictional worksheet"))
        content = Content.objects.create(module=module, item=self.item, order=0)
        self.url = reverse("lesson_media", args=[content.pk])
        self.course.students.add(self.student)

    def test_anonymous_download_redirects(self):
        self.assertEqual(self.client.get(self.url).status_code, 302)

    def test_unenrolled_download_rejected(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_enrolled_download_is_private_attachment(self):
        self.client.force_login(self.student)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response["Content-Disposition"])
        self.assertEqual(response["Cache-Control"], "private, no-store")
        self.assertEqual(b"".join(response.streaming_content), b"fictional worksheet")
        response.close()

    def test_owner_download_allowed(self):
        self.client.force_login(self.teacher)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        response.close()

    def test_revoked_enrollment_blocks_download(self):
        self.client.force_login(self.student)
        self.course.students.remove(self.student)
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_raw_media_path_not_served(self):
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(self.item.file.url).status_code, 404)



class VideoLessonTests(TestCase):
    def setUp(self):
        from .models import Video
        self.Video = Video
        users = get_user_model().objects
        self.teacher = users.create_user(username="video-teacher")
        self.student = users.create_user(username="video-student")
        self.other = users.create_user(username="video-other")
        subject = Subject.objects.create(title="Video", slug="video")
        self.course = Course.objects.create(owner=self.teacher, subject=subject,
            title="Video fixture", slug="video-fixture")
        self.module = Module.objects.create(course=self.course, title="Video")
        self.course.students.add(self.student)
        self.create_url = reverse("module_content_create", args=[self.module.pk, "video"])
        self.lesson_url = reverse("student_course_detail", args=[self.course.pk])

    def test_supported_video_saved_as_canonical_url(self):
        self.client.force_login(self.teacher)
        response = self.client.post(self.create_url, {"title": "Video fixture",
            "url": "https://youtu.be/Fixture0001?si=tracking"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.Video.objects.get().url,
                         "https://www.youtube.com/watch?v=Fixture0001")

    def test_untrusted_video_links_rejected(self):
        self.client.force_login(self.teacher)
        for url in ("https://youtube.com.example.invalid/watch?v=Fixture0001",
                    "http://youtu.be/Fixture0001", "https://example.invalid/video",
                    "https://youtube.com@evil.invalid/watch?v=Fixture0001"):
            with self.subTest(url=url):
                response = self.client.post(self.create_url, {"title": "Invalid", "url": url})
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "Enter an HTTPS")
        self.assertFalse(self.Video.objects.exists())

    def add_video(self, url):
        item = self.Video.objects.create(owner=self.teacher, title="Fixture video", url=url)
        Content.objects.create(module=self.module, item=item)
        return item

    def test_enrolled_student_gets_link_not_embed(self):
        self.add_video("https://vimeo.com/123456")
        self.client.force_login(self.student)
        response = self.client.get(self.lesson_url)
        self.assertContains(response, 'href="https://vimeo.com/123456"')
        self.assertContains(response, 'rel="noopener noreferrer"')
        self.assertNotContains(response, "<iframe")

    def test_legacy_invalid_link_not_rendered(self):
        self.add_video("https://example.invalid/watch")
        self.client.force_login(self.student)
        response = self.client.get(self.lesson_url)
        self.assertContains(response, "This video link is unavailable")
        self.assertNotContains(response, "https://example.invalid/watch")

    def test_unenrolled_student_cannot_open_video_lesson(self):
        self.add_video("https://vimeo.com/123456")
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.lesson_url).status_code, 404)

    def test_foreign_owner_video_hidden(self):
        item = self.Video.objects.create(owner=self.other, title="Foreign video",
                                         url="https://vimeo.com/123456")
        Content.objects.create(module=self.module, item=item)
        self.client.force_login(self.student)
        self.assertNotContains(self.client.get(self.lesson_url), "Foreign video")



class DemoSeedTests(TestCase):
    def test_requires_explicit_confirmation(self):
        from django.core.management import call_command, CommandError
        with self.assertRaises(CommandError):
            call_command("seed_demo")
        self.assertFalse(Course.objects.exists())

    def test_rejects_non_demo_database(self):
        from django.core.management import call_command, CommandError
        with self.assertRaises(CommandError):
            call_command("seed_demo", fictional=True)
        self.assertFalse(Course.objects.exists())

    def test_seed_and_refuse_overwrite(self):
        from django.core.management import call_command, CommandError
        from unittest.mock import patch
        with patch("courses.management.commands.seed_demo.require_demo_database"):
            call_command("seed_demo", fictional=True)
            course = Course.objects.get(slug="demo-planning")
            learner = get_user_model().objects.get(username="demo-learner")
            self.assertFalse(learner.has_usable_password())
            self.assertFalse(course.owner.has_usable_password())
            self.assertTrue(course.owner.has_perm("courses.add_course"))
            self.assertEqual(course.modules.count(), 2)
            self.assertEqual(Content.objects.filter(module__course=course).count(), 3)
            self.client.force_login(learner)
            self.assertContains(self.client.get(reverse("student_course_detail",
                args=[course.pk])), "Identify your priorities")
            with self.assertRaises(CommandError):
                call_command("seed_demo", fictional=True)
            self.assertEqual(Course.objects.count(), 1)


class CandidateRegressionTests(TestCase):
    setUp = CourseWorkflowTests.setUp
    def test_instructor_navigation_and_lesson_labels(self):
        item = Text.objects.create(owner=self.teacher, title="Readable lesson", content="Fiction")
        Content.objects.create(module=self.a, item=item, order=0)
        response = self.client.get(reverse("module_content_list", args=[self.a.pk]))
        self.assertContains(response, "Readable lesson")
        self.assertContains(response, "Instructor courses")
        self.assertContains(response, "Move lesson up")
        self.assertContains(response, "/static/js/order.js")
        self.assertNotContains(response, "ajax.googleapis.com")
        self.client.force_login(self.student)
        self.assertNotContains(self.client.get(reverse("student_course_list")), "Instructor courses")

    def test_reserved_course_slug_rejected(self):
        response = self.client.post(reverse("course_create"), {
            "subject": self.subject.pk, "title": "Reserved",
            "slug": "mine", "overview": "Fixture"})
        self.assertContains(response, "Choose a different course URL name")
        self.assertFalse(Course.objects.filter(slug="mine").exists())

    def test_invalid_enrollment_returns_safe_feedback(self):
        self.client.force_login(self.student)
        url = reverse("student_enroll_course")
        response = self.client.post(url, {"course": 999999})
        self.assertContains(response, "Browse courses", status_code=400)
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertFalse(self.course.students.filter(pk=self.student.pk).exists())

    def test_invalid_course_and_module_identifiers_return_404(self):
        self.client.force_login(self.student)
        self.course.students.add(self.student)
        self.assertEqual(self.client.get("/students/course/not-an-id/").status_code, 404)
        self.assertEqual(self.client.get(f"/students/course/{self.course.pk}/nope/").status_code, 404)
        self.assertEqual(self.client.get("/course/not-an-id/edit/").status_code, 404)

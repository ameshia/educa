"""Create a miniature fictional learning environment in an isolated database."""
import os
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from courses.models import Subject, Course, Module, Content, Text, File, Image, Video


def require_demo_database():
    db = settings.DATABASES["default"]
    if (
        os.environ.get("EDUCA_DEMO") != "1"
        or not settings.DEBUG
        or db["ENGINE"] != "django.db.backends.sqlite3"
        or Path(db["NAME"]).name != "educa-demo.sqlite3"
        or Path(db["NAME"]).resolve().name != "educa-demo.sqlite3"
    ):
        raise CommandError(
            "Use an isolated educa-demo.sqlite3 database with EDUCA_DEMO=1 and EDUCA_DEBUG=1."
        )


class Command(BaseCommand):
    help = "Seed a new, empty, explicitly fictional local Educa demo."

    def add_arguments(self, parser):
        parser.add_argument("--fictional", action="store_true",
                            help="Confirm that the target is a disposable fictional demo.")

    @transaction.atomic
    def handle(self, *args, **options):
        if not options["fictional"]:
            raise CommandError("Pass --fictional to confirm the demonstration data.")
        require_demo_database()
        users = get_user_model().objects
        if users.exists() or any(model.objects.exists() for model in
                (Subject, Course, Module, Content, Text, File, Image, Video)):
            raise CommandError("The demo database is not empty; no data was changed.")

        teacher = users.create_user(username="demo-instructor", first_name="Demo",
                                    last_name="Instructor")
        learner = users.create_user(username="demo-learner", first_name="Demo",
                                    last_name="Learner")
        teacher.user_permissions.add(*Permission.objects.filter(
            content_type__app_label="courses", codename__in=(
                "add_course", "change_course", "delete_course")))
        subject = Subject.objects.create(title="Personal productivity (demo)",
                                         slug="demo-productivity")
        course = Course.objects.create(owner=teacher, subject=subject,
            title="Planning a productive week (demo)", slug="demo-planning",
            overview="Fictional sample course for testing Educa. Not a published program.")
        lessons = [
            ("Choose priorities", [
                ("Identify your priorities", "Write down one task that matters this week."),
                ("Break it down", "Choose one small first action and a time to begin."),
            ]),
            ("Review your plan", [
                ("Reflect and adjust", "Review what worked and revise your next step."),
            ]),
        ]
        for index, (module_title, items) in enumerate(lessons):
            module = Module.objects.create(course=course, title=module_title, order=index)
            for order, (title, material) in enumerate(items):
                lesson = Text.objects.create(owner=teacher, title=title, content=material)
                Content.objects.create(module=module, item=lesson, order=order)
        course.students.add(learner)
        self.stdout.write(self.style.SUCCESS(
            "Created one fictional course, two modules, three lessons, and two demo users."))
        self.stdout.write("Accounts have no usable passwords. Set local passwords using changepassword.")

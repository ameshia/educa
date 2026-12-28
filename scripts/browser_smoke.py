"""Optional offline Chromium smoke test. Requires Playwright and Chromium.
All state is generated in a temporary directory. Never calls video providers.
Run with python scripts/browser_smoke.py [evidence directory].
"""
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
evidence = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else None
if evidence:
    evidence.mkdir(parents=True, exist_ok=True)

def mark(label):
    print(f"PASS: {label}", flush=True)

def screenshot(page, name):
    if evidence:
        page.screenshot(path=str(evidence / f"{name}.png"), full_page=True)

with tempfile.TemporaryDirectory(prefix="educa-browser-") as tmp:
    password = secrets.token_urlsafe(24)
    env = dict(os.environ, EDUCA_SECRET_KEY=secrets.token_urlsafe(48),
               EDUCA_DEBUG="1", EDUCA_DEMO="1", EDUCA_DB_PATH=f"{tmp}/educa-demo.sqlite3",
               EDUCA_MEDIA_ROOT=f"{tmp}/media", EDUCA_TEST_PASSWORD=password)

    def manage(*args):
        subprocess.run([sys.executable, "manage.py", *args], cwd=ROOT, env=env, check=True)

    manage("migrate", "--noinput")
    manage("seed_demo", "--fictional")
    manage("shell", "-c", "import os; from django.contrib.auth import get_user_model; "
           "U=get_user_model(); "
           "[(u.set_password(os.environ['EDUCA_TEST_PASSWORD']),u.save()) for u in U.objects.all()]")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    with open(Path(tmp) / "server.log", "w+") as log:
        server = subprocess.Popen([sys.executable, "manage.py", "runserver",
                                   f"127.0.0.1:{port}", "--noreload"],
                                  cwd=ROOT, env=env, stdout=log, stderr=log)
        try:
            for _ in range(80):
                try:
                    with urlopen(base, timeout=1) as response:
                        if response.status == 200:
                            break
                except OSError:
                    time.sleep(.2)
            else:
                raise RuntimeError("Local server did not start")

            with sync_playwright() as pw:
                options = {"headless": True}
                if os.environ.get("EDUCA_CHROMIUM"):
                    options["executable_path"] = os.environ["EDUCA_CHROMIUM"]
                browser = pw.chromium.launch(**options)
                context = browser.new_context(viewport={"width": 1280, "height": 860})
                attempted_external = []
                def route_request(route):
                    if route.request.url.startswith(base + "/"):
                        route.continue_()
                    else:
                        attempted_external.append(route.request.url)
                        route.abort()
                context.route("**/*", route_request)
                page = context.new_page()
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))

                def login(username):
                    page.goto(base + "/accounts/login/")
                    page.locator("#id_username").fill(username)
                    page.locator("#id_password").fill(password)
                    page.get_by_role("button", name="Log-in").click()
                    expect(page.get_by_role("link", name="My learning")).to_be_visible()

                login("demo-instructor")
                page.get_by_role("link", name="Instructor courses").click()
                page.get_by_role("link", name="Create new course").click()
                page.locator("#id_subject").select_option(index=1)
                page.locator("#id_title").fill("Fictional browser course")
                page.locator("#id_slug").fill("fictional-browser-course")
                page.locator("#id_overview").fill("Disposable quality assurance fixture.")
                page.get_by_role("button", name="Save course").click()
                expect(page.get_by_text("Fictional browser course", exact=True)).to_be_visible()
                card = page.locator(".course-info").filter(has_text="Fictional browser course")
                card.get_by_role("link", name="Edit modules").click()
                page.locator("#id_modules-0-title").fill("First fictional module")
                page.locator("#id_modules-1-title").fill("Second fictional module")
                page.get_by_role("button", name="Save modules").click()
                card.get_by_role("link", name="Manage contents").click()
                mark("Instructor logs in, creates course and two modules")
                page.get_by_role("link", name="Text", exact=True).click()
                page.locator("#id_title").fill("Fictional worksheet")
                page.locator("#id_content").fill("Write one fictional goal.")
                page.get_by_role("button", name="Save content").click()
                page.get_by_role("link", name="Video", exact=True).click()
                page.locator("#id_title").fill("Fictional video lesson")
                page.locator("#id_url").fill("https://example.invalid/watch")
                page.get_by_role("button", name="Save content").click()
                expect(page.get_by_text("Enter an HTTPS", exact=False)).to_be_visible()
                page.locator("#id_url").fill("https://youtu.be/Fixture0001?si=tracking")
                page.get_by_role("button", name="Save content").click()
                expect(page.get_by_text("Fictional video lesson (video)")).to_be_visible()
                mark("Text creation, invalid video rejection and supported video save")
                page.get_by_role("button", name="Move lesson up").nth(1).click()
                expect(page.locator("#order-status")).to_have_text("Order saved.")
                page.reload()
                expect(page.locator("#module-contents > [data-id]").first).to_contain_text("Fictional video lesson")
                page.get_by_role("button", name="Move module up").nth(1).click()
                expect(page.locator("#order-status")).to_have_text("Order saved.")
                page.reload()
                expect(page.locator("#modules > [data-id]").first).to_contain_text("Second fictional module")
                page.get_by_role("button", name="Move module up").nth(1).click()
                expect(page.locator("#order-status")).to_have_text("Order saved.")
                page.reload()
                expect(page.locator("#modules > [data-id]").first).to_contain_text("First fictional module")
                screenshot(page, "instructor")
                mark("Module and lesson ordering persists after reload without external scripts")
                module_url = page.url
                page.get_by_role("button", name="Sign out").click()
                expect(page.get_by_role("link", name="Sign in")).to_be_visible()
                login("demo-learner")
                assert page.get_by_role("link", name="Instructor courses").count() == 0
                assert page.goto(module_url).status == 404
                page.goto(base)
                page.get_by_role("link", name="Fictional browser course").click()
                page.get_by_role("button", name="Enroll now").click()
                expect(page.get_by_text("Fictional video lesson", exact=True)).to_be_visible()
                video = page.get_by_role("link", name="Watch video (opens external site)")
                expect(video).to_have_attribute("href", "https://www.youtube.com/watch?v=Fixture0001")
                expect(page.get_by_text("Write one fictional goal.")).to_be_visible()
                assert page.locator("iframe").count() == 0
                screenshot(page, "learner")
                lesson_url = page.url
                page.get_by_role("link", name="My learning").click()
                expect(page.get_by_text("Fictional browser course", exact=True)).to_be_visible()
                mark("Learner enrollment, private text/video link, catalog and my learning")
                page.get_by_role("button", name="Sign out").click()
                page.goto(lesson_url)
                expect(page.locator("#id_username")).to_be_visible()
                mark("Learner cannot manage instructor content; anonymous lesson redirects to login")
                assert not errors, errors
                assert not attempted_external, attempted_external
                mark("No browser JavaScript errors or external network requests")
                browser.close()
        finally:
            server.terminate()
            server.wait(timeout=10)

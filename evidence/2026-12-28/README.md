# Educa candidate validation — December 28, 2026

**Verdict: local fictional demo passes; not production-approved.**

Baseline: `0282990cd6af19e4b500046bd29620bd14c61501` on `chatgpt/educa-modernization`. Master observed at `a25ebcaab4677aebb4957ee3b829467528d385eb`. Python 3.12.16; Django 5.2.20; django-embed-video 1.5.0; Pillow 13.0.0; Chromium 158.0.8127.0.

## Results
- Baseline: 31 tests passed. Migration check detected four related-name field differences. Against a fictional database, invalid enrollment POST, direct enrollment GET and malformed course ID gave HTTP 500.
- Candidate: clean migrations including 0005; no model/migration drift; system check no issues; 35 Django tests passed. Regression coverage includes instructor navigation and readable lesson titles, reserved course slugs, invalid enrollment and malformed route identifiers.
- Real headless Chromium: instructor login, course creation, two modules, text creation, rejected invalid video URL, accepted canonicalized YouTube URL, persisted module/lesson ordering, learner login, catalog and enrollment, text/video access, other-role restriction, logout and anonymous redirect. Six browser checkpoints passed, no browser JS errors and no external network calls. All test accounts/data are fictional and generated in a disposable directory.
- Historical tracked database SHA-256 unchanged before/after; no historical DB opened, historical media accessed, or database/media uploaded. No production deployment.

## Evidence
- [Django test output](django-tests.log)
- [Browser smoke output](browser-smoke.log)
- [Instructor screenshot](instructor.png)
- [Learner screenshot](learner.png)

## Defects fixed
- Align historical migration state with model declarations (0005); no new course features.
- Invalid enrollment POST now gives readable HTTP 400, GET gives 405 and invalid numeric identifiers return 404 rather than 500.
- Prevent the two reserved catalog slugs from shadowing instructor routes.
- Restore discoverable instructor navigation and human-readable lesson names.
- Replace CDN-dependent drag sorting with local keyboard-operable move buttons that report success/failure and persist through reload. Remove external font/script dependencies. This deliberately changes only ordering interaction, not the underlying API.

## Run it
Follow [MODERNIZATION.md](../../MODERNIZATION.md), or run `bash scripts/local_demo.sh` with the locked dependencies installed. Optional browser regression: install Playwright and provide a compatible Chromium, then run `EDUCA_CHROMIUM=/path/to/chromium python scripts/browser_smoke.py /tmp/educa-evidence`. All browser requests outside the loopback server are blocked by the test.

The video fixture is syntactically valid but fictional, not a verified playable video. No embedded playback, availability checks, captions, private hosting or completion tracking were tested or implemented. The legacy UI is intentionally retained. Further independent acceptance, licensing, accessibility, privacy and security review remain outstanding before commercialization.

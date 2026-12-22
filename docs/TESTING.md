# Testing and verification

Historical team report: final-design, December 17, 2026. The report records 55/55 Django tests passing (31.609 seconds) in a local PostgreSQL container, successful frontend build and browser checks. These are historical reported results, not a new test run in this portfolio repository.

Covered areas: permissions, CSRF, concurrent booking, idempotency, versioning, session expiry, bilingual recommendations, organization statistics, network recovery and mobile navigation. Responsive checks covered 360–1440 px.

With an authorized source checkout and an isolated demo environment:

```sh
npm --prefix frontend ci
npm --prefix frontend run build
docker compose exec -T web python manage.py check
docker compose exec -T web python manage.py test core
```

No production load or real pilot impact is claimed. The public deployment was not tested in the historical final-design report. Test sources are not included in this portfolio repository.

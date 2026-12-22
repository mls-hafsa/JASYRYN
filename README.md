# JASYRYN

**Bilingual career exploration platform for school students in Kazakhstan.**

YouthEra Hackathon 2026 · Team TIGRESSES · Top 15 finalist

![JASYRYN homepage](docs/screenshots/home.png)

## Overview

JASYRYN helps students explore careers through short, practical professional simulations in Kazakh and Russian. Students can find tasks by interests, available time and device, submit structured solutions, receive feedback and improve their work.

- 12 bilingual career simulations
- Rule-based recommendations and search
- Student, mentor and organization dashboards
- Versioned submissions and mentor feedback
- Role-based access, CSRF protection, transactional capacity and idempotent submissions
- Separate demonstration environment with fictional data

## Screenshots

| Career catalog | Kazakh mobile interface |
| --- | --- |
| ![Catalog](docs/screenshots/catalog.png) | ![Mobile home](docs/screenshots/360-home-kk.png) |

Screenshots from the team's final-design local browser tests, December 2026.

## Technology

| Layer | Stack |
| --- | --- |
| Frontend | React, TypeScript, Vite |
| Backend | Python, Django |
| Database | PostgreSQL |
| Deployment | Docker Compose, Gunicorn, WhiteNoise |
| Testing | Django tests, Playwright |
| Separate demo | Cloudflare Workers, D1 |

## Architecture

```mermaid
flowchart LR
    UI[React / TypeScript] --> API[Django API]
    API --> PG[(PostgreSQL)]
    Admin[Django Admin] --> PG
    UI --> Demo[Separate demo Worker]
    Demo --> D1[(D1)]
```

The full application and public demo use separate databases and sessions.

## Getting started

Requires Python 3.10+ and Docker with Compose v2.

```bash
git clone https://github.com/mls-hafsa/JASYRYN.git
cd JASYRYN
python3 scripts/setup.py
docker compose up -d --build --wait
docker compose ps
```

Open http://localhost:3000. On Windows, use `py scripts/setup.py` if needed.

## Tests

```bash
docker compose exec -T web python manage.py check
docker compose exec -T web python manage.py test core
```

The historical final-design report dated December 17, 2026 records 55/55 Django tests passing, frontend build and browser checks. The imported snapshot has not been independently executed in this repository.

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [HTTP API](docs/API.md)
- [Local setup](docs/RUNNING.md)
- [Testing](docs/TESTING.md)

## Demo

[Original educational demo](https://jasyryn-tigresses.beneficialfluke4.chatgpt.site/) — external team deployment; current availability could not be verified. Use fictional data only.

## Team and provenance

Hafsa Mels — team captain and developer. JASYRYN is a collaborative TIGRESSES project, not a solo implementation. AI-assisted development tools, including OpenAI Codex, were used for implementation, testing and documentation.

This public repository contains an authorized application snapshot from the team repository's final-design branch, with 80 application and test files verified against their source blob hashes. Three reviewed interface screenshots are included. Private research records and submission archives were excluded. The original team's repository and commit history remain separate. Third-party notices are retained; no new license is asserted.

This is a working hackathon prototype, not a validated production service. Real-world pilot outcomes and impact metrics have not been confirmed.

## Русский

JASYRYN — двуязычная платформа профориентации школьников Казахстана. Ученик выбирает профессиональную пробу, выполняет задание, получает обратную связь и дорабатывает решение. Проект создан командой TIGRESSES в рамках YouthEra Hackathon 2026 и вошёл в ТОП-15 финалистов.

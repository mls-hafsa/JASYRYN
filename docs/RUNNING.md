# Running the original application

This repository now includes the authorized application snapshot. The following commands are inherited from the original team's instructions; this import has not been independently run.

Prerequisites: Python 3.10+, Docker with Compose v2. In the source directory containing compose.yaml:

```sh
python3 scripts/setup.py
docker compose up -d --build --wait
docker compose ps
```

On Windows use py instead of python3 if needed. Open http://localhost:3000. Stop with docker compose stop. Use generated local secrets; never commit .env. Use fictional test data only.

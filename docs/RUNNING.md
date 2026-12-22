# Running the original application

These instructions require an authorized copy of the original team source. They cannot be executed from this documentation-only repository.

Prerequisites: Python 3.10+, Docker with Compose v2. In the source directory containing compose.yaml:

```sh
python3 scripts/setup.py
docker compose up -d --build --wait
docker compose ps
```

On Windows use py instead of python3 if needed. Open http://localhost:3000. Stop with docker compose stop. Use generated local secrets; never commit .env. Use fictional test data only.

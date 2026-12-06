# LEP Multi-Country Platform

This Django prototype supports country operations in Westeros, Essos, and Ulthos and consolidated reporting for LEP headquarters. It extends the supplied Django and Bootstrap starter with country memberships, a synthetic demo, and a tenant-scoped REST API.

## Run locally

Use Python 3.13. SQLite is enabled by default for quick setup. PostgreSQL was also used for verification.

```sh
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py createsuperuser
python manage.py runserver
```

On Windows, create the environment with `py -3.13 -m venv .venv` and activate it with `.\.venv\Scripts\Activate.ps1`. Open [Django Admin](http://127.0.0.1:8000/admin/) to create ordinary demo users and provision their access.

- For headquarters, add a user to **LEP Administrators**. Sign in at the [dashboard](http://127.0.0.1:8000/) to see **300** synthetic beneficiaries across three countries.
- For a country administrator, create a **Country membership** with role **Country administrator** for Essos. The account sees Essos and can create a record through the API. Essos initializes new registrations as **Pending review**.
- For a country officer, assign **Country officer** in Westeros. The account sees Westeros and can list its records. The Essos dashboard is unavailable to that user.
- For an API demo, use `python manage.py drf_create_token USERNAME`, set the token in a local shell variable, and follow the [API examples](API.md). Keep generated tokens out of source control.

Use `seed_demo` on a demo database. It adds only missing demo rows and preserves existing country settings. Fresh seed counts are Westeros 120, Essos 85, and Ulthos 95. Django superuser privileges grant access to provisioning, while the LEP group and country memberships determine application tenant access.

## PostgreSQL and deployment settings

Create an empty PostgreSQL database and export the variables from [the example environment](.env.example) in your shell or process configuration. Django reads environment variables directly. For example, with a local database and a role configured on it:

```sh
export POSTGRES_DB=lep POSTGRES_USER=lep POSTGRES_HOST=localhost POSTGRES_PORT=5432
python manage.py migrate
python manage.py seed_demo
```

Supply `POSTGRES_PASSWORD` where authentication requires it and set `POSTGRES_SSLMODE=verify-full` with the database provider's CA configuration for production. For a shared environment, use `DJANGO_DEBUG=False`, supply a strong `DJANGO_SECRET_KEY`, and set `DJANGO_ALLOWED_HOSTS` to the deployed hostname. Enable `DJANGO_TRUST_PROXY_PROTO=True` only behind a trusted proxy that replaces client-supplied forwarding headers. Use Redis for shared throttling, serve static assets from the web tier, and check the deployment with `python manage.py check --deploy` under the deployed settings. See [deployment and tenant architecture](ARCHITECTURE.md).

## Verification

```sh
python manage.py test
python manage.py makemigrations --check --dry-run
python -m pip install 'coverage>=7.10,<8'
python -m coverage run --branch --source=core,ve_platform manage.py test
python -m coverage report --omit='*/test*.py,*/migrations/*.py' --fail-under=30
```

Run the same suite with the PostgreSQL variables set to exercise that backend. The database role used for these tests needs permission to create a disposable test database. The submission passed 19 tests on SQLite and PostgreSQL 18 with Python 3.13. Branch-enabled application coverage on SQLite was **91%**, excluding tests and migrations. A fresh PostgreSQL smoke test verified that repeated seeding retained 300 records and that creating an Essos registration produced an Essos total of 86 and a headquarters total of 301.

- [Architecture and ER diagram](ARCHITECTURE.md)
- [API contract, authentication, and examples](API.md)
- [Technical decisions, reflection, and AI assistance disclosure](TECHNICAL_DECISIONS.md)

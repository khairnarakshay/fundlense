
# Setting Up `pgvector` with PostgreSQL and Django (Linux)

> **On Windows?** See the [Windows Setup Guide](./pgvector_windows.md).

This guide covers installing the `pgvector` PostgreSQL extension on Linux and configuring a Django project to use vector embeddings and indexes.

---

## 1. Install `pgvector` into PostgreSQL

Installing `pgvector` via `pip` only installs the Python client library. You must also install the compiled C extension into your PostgreSQL server.

Check your installed PostgreSQL major version first:

```bash
psql --version
```

### Method A: Install via `apt` (Ubuntu / Debian — Recommended)

If you use the official PostgreSQL APT repository (`pgdg`), install the prebuilt package matching your PostgreSQL major version (e.g., `15`, `16`, or `17`):

```bash
sudo apt update
sudo apt install postgresql-<VERSION>-pgvector
```
*(Example for PostgreSQL 16: `sudo apt install postgresql-16-pgvector`)*

Restart PostgreSQL:

```bash
sudo systemctl restart postgresql
```

### Method B: Build from Source (Any Linux Distro)

If `pgvector` is not available in your distro's package manager:

```bash
# Install build tools and PostgreSQL server headers
sudo apt update
sudo apt install -y build-essential git postgresql-server-dev-<VERSION>

# Clone and compile pgvector
cd /tmp
git clone --branch v0.8.0 https://github.com
cd pgvector
make
sudo make install

# Restart PostgreSQL
sudo systemctl restart postgresql
```

---

## 2. Install Python Dependencies

Activate your virtual environment and install `pgvector` (and `psycopg2-binary` if not already installed):

```bash
pip install pgvector psycopg2-binary
```

Save the installed package version to `requirements.txt`:

```bash
pip freeze | grep -i "pgvector" >> requirements.txt
```

---

## 3. Configure Django `settings.py`

If your models use `HnswIndex` or `IvfflatIndex` from `pgvector.django`, add `'django.contrib.postgres'` to `INSTALLED_APPS`:

```python
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.postgres",  # Required for HnswIndex / IvfflatIndex
    # Your apps...
]
```

---

## 4. Enable `VectorExtension` in Migrations

1. Generate your app's initial migration:
   ```bash
   python manage.py makemigrations <your_app_name>
   ```
2. Open the generated migration file (e.g., `<your_app_name>/migrations/0001_initial.py`) and add `VectorExtension()` as the **first** operation before any table using `VectorField` is created:

```python
from django.db import migrations, models
from pgvector.django import VectorExtension


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        # ...
    ]

    operations = [
        VectorExtension(),  # Enables CREATE EXTENSION IF NOT EXISTS vector;
        migrations.CreateModel(
            # Your models...
        ),
    ]
```

> **Linux Permission Note:** Enabling an extension requires PostgreSQL `SUPERUSER` privileges on the database user. If `migrate` or `test` fails with `permission denied to create extension "vector"`, grant superuser to your dev user in `psql`:
> ```sql
> ALTER USER <your_db_user> WITH SUPERUSER;
> ```

---

## 5. Apply Migrations and Verify

Apply the migrations to your database:

```bash
python manage.py migrate
```

To verify that the extension is active in PostgreSQL, run the following SQL query in `psql`:

```sql
SELECT * FROM pg_extension WHERE extname = 'vector';
```

You can also verify your setup by running Django's test suite:

```bash
python manage.py test <your_app_name>
```

---

**Related Guides:**
- [Setting Up `pgvector` on Windows](./pgvector_windows.md)

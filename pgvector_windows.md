# Setting Up `pgvector` with PostgreSQL and Django (Windows)

> **On Linux?** See the [Linux Setup Guide](./pgvector_linux.md).

This guide covers installing the `pgvector` PostgreSQL extension on Windows and configuring a Django project to use vector embeddings and indexes.

---

## 1. Install `pgvector` into PostgreSQL

Installing `pgvector` via `pip` only installs the Python client library. You must also install the compiled C extension into your PostgreSQL server directory.

1. **Check your PostgreSQL version** by inspecting `C:\Program Files\PostgreSQL\` (e.g., `15`, `16`, or `17`).
2. **Download the prebuilt Windows binary ZIP** matching your PostgreSQL major version from [andreiramani/pgvector_pgsql_windows](https://github.com) (e.g., `vector.v0.8.0-pg16.zip`).  
   > **Note:** Do not download `Source code (zip)` from the main `pgvector` repository unless you plan to compile it with Visual Studio C++ Build Tools.
3. **Extract the ZIP** and copy its files into your PostgreSQL installation directory:
   - Copy `lib\vector.dll` → `C:\Program Files\PostgreSQL\<VERSION>\lib\`
   - Copy `share\extension\vector.control` and all `vector--*.sql` files → `C:\Program Files\PostgreSQL\<VERSION>\share\extension\`
4. **Restart the PostgreSQL service:**
   - Press `Win + R`, type `services.msc`, and press **Enter**.
   - Find **`postgresql-x64-<VERSION>`**, right-click it, and select **Restart**.

---

## 2. Install Python Dependencies

Activate your virtual environment and install `pgvector` (and `psycopg2-binary` if not already installed):

```powershell
pip install pgvector psycopg2-binary
```

Save the installed package version to `requirements.txt`:

```powershell
pip freeze | findstr /I "pgvector" >> requirements.txt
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
   ```powershell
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

---

## 5. Apply Migrations and Verify

Apply the migrations to your database:

```powershell
python manage.py migrate
```

To verify that the extension is active in PostgreSQL, run the following SQL query in `psql` or pgAdmin:

```sql
SELECT * FROM pg_extension WHERE extname = 'vector';
```

You can also verify your setup by running Django's test suite:

```powershell
python manage.py test <your_app_name>
```

---

**Related Guides:**
- [Setting Up `pgvector` on Linux](./pgvector_linux.md)


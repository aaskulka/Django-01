# Django-01

An independent Django backend using SQLite and the built-in Django admin. It does not connect to the earlier FastAPI/React application.

## Setup

Use Python 3.10 or later. Create a virtual environment on the operating system where you will run the project; virtual environments are not portable between Linux and Windows.

Windows PowerShell, from the project directory:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
```

If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned` in that PowerShell window, then retry activation.

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
```

The project uses its own SQLite database at `db.sqlite3` in this workspace.

Set the `DJANGO_SECRET_KEY` environment variable to a private, persistent random value to keep sessions valid across server restarts. Without it, a temporary key is generated at startup and existing sessions will be invalidated after a restart. Never commit or share the key. These settings are for local development, not production.

## Seed Devices

After applying migrations, add the predefined devices with:

```bash
python manage.py seed_devices
```

The command reports created records, existing seed IDs, and the current total. It uses `get_or_create` by device ID, so rerunning it does not duplicate or overwrite records. Existing learner records are never deleted or updated, including records that already use a seed ID.

On an empty device table, the command adds 15 devices: 5 routers, 5 switches, and 5 servers across Chennai, Bengaluru, Hyderabad, Coimbatore, and Mumbai. The dashboard then shows 15 total, 11 online, 4 offline, and 5 locations. Existing records or matching IDs can change these totals.

## Django ORM

The Django ORM maps the `Device` model to a database table and lets you query it with Python. Open the Django shell with:

```bash
python manage.py shell
```

For example, explore the devices:

```python
from devices.models import Device

Device.objects.all()
Device.objects.count()
Device.objects.filter(status=Device.Status.ONLINE)
Device.objects.filter(device_type=Device.DeviceType.ROUTER)
Device.objects.filter(location='Chennai')
Device.objects.filter(device_name__icontains='router')
```

The ORM maps `Device` to a SQLite table and fields to columns. `all()` builds a `SELECT`, `filter()` adds `WHERE` conditions, `count()` issues a `COUNT`, and `icontains` performs a case-insensitive substring match. QuerySets are generally evaluated when their results are needed; Django passes values to the database as parameters. Use `print(Device.objects.filter(location='Chennai').query)` to inspect the generated query.

To add a device, create a `Device` with its required fields and call `save()`, or use `Device.objects.create(...)`. To change an existing device, update its attributes and call `save()`; call `delete()` to remove it. Device IDs must be unique, and status defaults to `Online`. Exit the shell with `exit()`.

## Migrations

After changing a model, generate a migration and apply it to the local database:

```bash
python manage.py makemigrations devices
python manage.py migrate
```

Migrations record model changes so Django can update the database schema. Include the generated migration files when sharing the project. Use `python manage.py showmigrations devices` to see which device migrations are applied.

## Admin

Create an admin account interactively:

```bash
python manage.py createsuperuser
```

Enter a username, email address, and password when prompted. The password is not displayed while typing. Then run:

```bash
python manage.py runserver 127.0.0.1:8085
```

Open http://127.0.0.1:8085/admin/ and sign in to add, edit, search, filter, and delete devices.

## Frontend And MTV

Open http://127.0.0.1:8085/ for the overview or http://127.0.0.1:8085/devices/ for the inventory. The inventory filters use GET requests and do not modify devices. Adding a device opens Django Admin and requires an authorized login.

Django's Model-Template-View (MTV) request flow is: browser -> URL -> view -> model/ORM -> SQLite -> template -> browser. The URL selects a view, the view queries the `Device` model through the ORM, and the template renders the results into HTML for the browser.

## Screenshot Checklist

- Overview showing the actual device and location counts.
- Device inventory showing the table and search/type/status filters.
- Inventory with a search or filter applied.
- Django Admin devices list showing search and type/status filters.
- Django Admin device creation page, without exposing credentials.

## Verification

```bash
python manage.py check
python manage.py makemigrations
python manage.py migrate
python manage.py makemigrations --check --dry-run
python manage.py showmigrations devices
python manage.py test
```

The generated settings are for local development, not production.
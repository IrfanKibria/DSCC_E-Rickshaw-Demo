# DSCC Smart E-Rickshaw — Django / MySQL development release 0.1

**Local UAT source release. NOT a completed government application, NOT a production deployment.** All money, organizations, identifiers and documents are fictional test records. No Sonali Bank or other payment gateway code, configuration, credentials or bank network calls are included. This is an actual Django source project, not a PHP conversion. The two portal boundaries and essential domain services are implemented in source; unimplemented entries remain reserved. A local guard and loopback-only allowed hosts prevent ordinary public access. Do not remove them to publish this build.

## 1. Local setup — VS Code and Git Bash (no BAT files)

Requirements: Python 3.12 (your existing installation), Django 5.2 LTS, MySQL 8.0.11+ or MariaDB 10.5+ (a supported maintained version is strongly preferred), InnoDB, and access to phpMyAdmin. **Older XAMPP packages commonly ship MariaDB 10.4; that does not satisfy Django 5.2.** In phpMyAdmin SQL, run `SELECT VERSION();` first. If incompatible, do not downgrade Django or bypass its version checks; use a compatible separately installed database or upgrade XAMPP after backing up your other databases. Official database requirements: https://docs.djangoproject.com/en/5.2/ref/databases/ . Python package downloads require internet access once.

1. Extract the project ZIP. In VS Code open the folder containing `manage.py`, `config/`, `apps/`, `templates/`, `static/`, `database/`. You can copy these files to your existing GitHub repository after reviewing any existing source; do not overwrite a populated project or commit secrets. No need to place Django under `htdocs`.
2. Start MySQL in XAMPP. Start Apache only for phpMyAdmin (`http://localhost/phpmyadmin`).
3. Create a **new, empty** database named `dscc_erickshaw_django` with `utf8mb4_unicode_ci` (different from the Laravel database). Alternatively use the included `database/DSCC_Create_Database.sql` in phpMyAdmin SQL / Import with server-level access. This SQL creates the empty database only. It does not contain a full schema. If that name already contains unrelated tables, stop and inspect; don't delete existing tables or import over them.
4. In VS Code select your Python 3.12 interpreter. In Git Bash, in the project directory, run `python --version`. Install the dependencies as requested on your PC, without a venv initially:

```bash
python -m pip install -r requirements.txt
python -m pip check
python -m django --version
```

If `python` points to a different version, use `py -3.12` instead of `python` consistently. Later create an isolated venv and reinstall the same requirements for repeatable deployment. The manifest specifies version ranges, not a validated lockfile.

5. Copy the environment template once (do not overwrite an existing .env):

```bash
cp -n .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

Open `.env` in VS Code. Paste the generated value after `SECRET_KEY=`. Use your real local database credentials. Default local XAMPP settings are below; the blank password is a local-only example, not a production recommendation:

```ini
DEBUG=True
DB_NAME=dscc_erickshaw_django
DB_USER=root
DB_PASSWORD=
DB_HOST=127.0.0.1
DB_PORT=3306
SECRET_KEY=PASTE_YOUR_GENERATED_SECRET_HERE
```

6. Check the DB connection and migration consistency **before** initializing the database:

```bash
python manage.py check_local_db
python manage.py check
python manage.py makemigrations --check --dry-run
```

If a check fails, retain the output and stop. In particular, do not use `--fake` or import the old Laravel schema. The included `0001_initial.py` is source-derived and not yet validated on a running Django/MySQL environment. A full SQL dump is intentionally not fabricated; Django's migrations create the matching schema and migration history.

7. Initialize the fresh database and create your admin:

```bash
python manage.py migrate
python manage.py seed_dscc
python manage.py createsuperuser
```

Enter `superadmin` (or any chosen username) and a new 12+ character password when prompted. The optional seed command creates the test accounts using a password you choose locally:

```bash
python manage.py seed_demo_users
```

It prints the usernames. No default password or API credentials are bundled. `seed_dscc` is idempotent and preserves existing settings; demo account seeding skips existing users. Factory user accounts are created only after the manufacturer approval path creates the organization.

8. Run Django locally:

```bash
python manage.py runserver 127.0.0.1:8000
```

- Master Portal: http://127.0.0.1:8000/master/login/
- Public/Citizen Portal: http://127.0.0.1:8000/
- Manufacturer application: http://127.0.0.1:8000/manufacturer/apply/
- Branding: sign in as Super Admin, then **15. System Configuration → 15.15 Appearance & Branding / Logo Management**.

Use `Ctrl+C` to stop the Django server. No additional Apache configuration, BAT file, MSSQL, PHP or Composer is required. Do not make the local server reachable from the internet. Use fictional data only.

## 2. Export the actual full SQL file after setup

Once migration and seeding succeed, phpMyAdmin can export the initialized database as SQL (Structure + Data). This is the schema-compatible dump requested for later import. Select `dscc_erickshaw_django`, click **Export → Custom → SQL**, choose the tables and export structure and data. For a clean setup, export before creating demo accounts or entering any test data; keep the export private. Django migration records, content types, and system menu/role data will then match the source. Do not export actual credentials, session records, or citizen information into a public distribution. Before restoring a clean dump, use a fresh target database and verify `python manage.py showmigrations` and `python manage.py migrate --plan`. Do not migrate a legacy Laravel database.

## 3. Architecture and source map

The two portals share one Django application and one database. This first increment uses one `apps/core` Django app with separate modules for models, forms, services, workflow rules, permission checks, views, and context processors. It can be split into business apps in subsequent releases without making redundant portals. `config/settings.py` reads `.env`. `config/urls.py` defines named URL routes. `templates/base.html` and `templates/components/` implement shared page structure. `static/dscc.css` contains common design tokens and responsive styles; `static/dscc.js` handles mobile navigation, search, confirmation and printing. This build intentionally uses local CSS and plain JavaScript rather than Bootstrap/HTMX assets; no internet/CDN is required for the UI. English comments explain key decisions. The UI supports a shared logo, four administrator-controlled themes, responsive layout, menu search and Bangla menu labels/selected login labels. Full Bangla translations and browser accessibility verification are pending.

Core data entities: User, Role, Organization, Menu, Branding, Application, Chassis, FeeRate, Invoice, Payment, Reconciliation and Audit. Key workflow state rules live in `workflow.py`. `services.py` controls atomic updates, invoice snapshots, chassis allocation, UAT payment posting, QC and independent reconciliation approval. UI visibility is separate from backend authorization; factory scope is own organization and citizen scope is own records. Role templates have a fixed institution kind, and menu/action grants can be adjusted within those roles. Some high-level management screens remain Super Admin only. Single-jurisdiction institutional data visibility is deliberately limited to fictional local data; full zone, ward and inspector assignment scopes are not implemented.

## 4. What is included and what is not

Original baseline: the prior `DSCC_Master_Portal_Menu_Permission_Bangla.docx`, permission matrix tables 18–33 (189 exact source Bengali submenu names and role eligibility entries) plus the 6 previously agreed additional codes (4.12, 6.14, 13.14–13.16, 15.15). The source JSON preserves all 195 records and 16 parent menus. `database/menu_implementation_status.csv` identifies actual mapped source destinations versus reserved rows. A mapped row is NOT a guarantee of full functionality; several entries share a common filtered application/record screen. The original report catalog has 13 categories; eight starter report listings/Excel exports are mapped, five remain reserved.

Implemented in source, not runtime verified:
- Separate citizen and master login, account registration and initial superuser creation; institution account creation and suspension, role grants, searchable menus, own-record checks, shared logo upload and theme configuration.
- Manufacturer application with private UUID tracking, Corporation verification, technical review, committee recommendation, government decision, manufacturing approval and factory organization creation. Public manufacturer correction, verified OTP, legal documents and comprehensive identity verification are not yet implemented.
- Chassis quantity request, approval before invoice, payment simulation before allocation, unique UAT chassis identifiers, production status, QC and sale to an existing UAT citizen account. Return and correction paths for quantity; 500 per request is a fictional test cap, not a policy limit.
- Initial registration from a sold chassis, general fee, fitness request and fee, inspection schedule/centre, pass/fail/reinspection, DMP countersignature, UAT fitness reference, formal license application, corporation approval, license invoice, simulated verified payment, temporary plate reference, print authorization, recorded physical printing, three QC checks, dispatch, failed delivery and confirmation. Certificate validity periods, vehicle type/model checks, legacy vehicles and official license templates need finalized policy and further development.
- QR test verification after delivery (minimum public data), UAT print attempt / UV tracking identifier, QC record, receipt and browser-printable non-official documents. No real security artwork, no physical printing control, no official QR plate, no approved microtext or UV manufacturing specifications, no delivery API or replacement workflow.
- Fictional fee settings (100/200/500/100 BDT) and UAT transactions, invoice snapshots, manual settlement match and independent approval, basic mismatch status. No bank gateway, payment API, real funds, payment callback, reconciliation file import, mismatch resolution workflow, refunds or real settlement. No gateway config page; the original 15.11 catalog row remains reserved.
- Database-driven dashboard counts, basic lists, search, pagination, eight starter Excel report categories, audit event records and browser-printable receipts. No complete analytics/Chart.js dashboards, full official PDF outputs or full 13 report implementations.

Remaining: full driver licensing/training, zone/routes/quota, DMP case/enforcement, infrastructure/charging/parking/battery/recycling, renewal/ownership transfer/reissue/appeals, all reserved submenus, configurable workflow versions, additional permissions and field-level authorization, organizations/user types/role creation CRUD, notifications, identity/OTP and password recovery/2FA, policy configuration, official document production, robust financial controls, complete Bangla translations, responsive/browser and security testing. See the catalog and UAT checklist. This is deliberately not a final deployment package.

## 5. Testing

Offline rule tests (no Django required): `python -m unittest discover -s tests -v`. The separate Django integration tests in `apps/core/tests.py` need the actual dependencies and database. On your local PC only, with a database account able to create an isolated test database, run `python manage.py test apps.core`. Django creates a separate test database (usually `test_dscc_erickshaw_django`); never point this to a production server. Then follow `UAT_CHECKLIST.md`. After completing local runtime tests, review all failed cases and permissions before adding additional modules.

## 6. Future cPanel deployment

The `passenger_wsgi.py` entry point is included for future integration only. Namecheap's actual Python app support, MySQL/MariaDB version, mysqlclient installation and WSGI/static configuration must be verified. This build is intentionally blocked from public use. A later production deployment needs approved security/privacy/financial policies, protected private source and media directories, no test accounts or fake payments, proper domain/HTTPS/cookie configuration, secrets, backup/restore, independent security review, complete implementation and UAT. Do not use a production database or real citizen information for this release. Sonali Bank integration remains postponed as requested.

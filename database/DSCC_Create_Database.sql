-- DSCC local UAT only: creates an EMPTY database, not a complete schema dump.
-- Existing Laravel tables must not be reused. Create a fresh database if necessary.
-- After import, run: python manage.py migrate && python manage.py seed_dscc
CREATE DATABASE IF NOT EXISTS `dscc_erickshaw_django`
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

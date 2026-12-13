#!/usr/bin/env bash
find . \( -path './.git' -o -path './tmp/venv' \) -prune -o \
    -exec chown root:www-data {} +
find . \( -path './.git' -o -path './tmp/venv' \) -prune -o \
    -type d -exec chmod 750 {} + -o -type f -exec chmod 640 {} +
chmod 750 ./call-deploy.sh ./deploy.sh ./permissions.sh ./precommit.sh \
    ./pull-db.sh ./push-db.sh ./run.sh ./manage.py ./production_manage.py
chmod -R 770 ./tmp/media
find ./tmp/media -type f -exec chmod 660 {} +
chmod 770 ./tmp
chmod 660 ./tmp/django.log ./tmp/db.sqlite3
chmod 755 ./tmp/venv/lib/python3.11/site-packages/selenium/webdriver/common/linux/selenium-manager

#!/bin/sh
# Prepare the database, then hand over to Apache.
set -e
php /var/www/html/bin/migrate.php
exec "$@"

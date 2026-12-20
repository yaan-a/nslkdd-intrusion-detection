# PHP API image. The "vendor" stage installs production packages; the "runtime"
# stage serves the API with Apache and contains no Composer or dev tools.
FROM composer:2 AS vendor
WORKDIR /app
COPY composer.json composer.lock ./
RUN composer install --no-dev --no-scripts --no-autoloader --prefer-dist --no-interaction
COPY src/ src/
RUN composer dump-autoload --no-dev --classmap-authoritative

FROM php:8.4-apache AS runtime
RUN docker-php-ext-install pdo_mysql \
    && a2enmod rewrite \
    && mv "$PHP_INI_DIR/php.ini-production" "$PHP_INI_DIR/php.ini"
COPY docker/apache.conf /etc/apache2/sites-available/000-default.conf
COPY docker/entrypoint.sh /usr/local/bin/app-entrypoint
RUN chmod +x /usr/local/bin/app-entrypoint

WORKDIR /var/www/html
COPY --from=vendor /app/vendor vendor/
COPY bin/ bin/
COPY data/ data/
COPY public/ public/
COPY src/ src/

EXPOSE 80
# Healthy only when the API reaches both the database and the inference service.
HEALTHCHECK --interval=10s --timeout=5s --start-period=60s --retries=6 \
    CMD curl -fsS http://127.0.0.1/api/health || exit 1
ENTRYPOINT ["app-entrypoint"]
CMD ["apache2-foreground"]

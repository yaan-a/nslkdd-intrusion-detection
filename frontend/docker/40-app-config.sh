#!/bin/sh
# Write the browser-side configuration from the container's environment.
set -e
printf '{ "apiUrl": "%s" }\n' "$API_URL" > /usr/share/nginx/html/assets/config.json

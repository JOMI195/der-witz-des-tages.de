#!/bin/sh
set -e

HTML_DIR=/usr/share/nginx/html
SEO_DIR="$HTML_DIR/seo"

mkdir -p "$SEO_DIR"

# The volume is created from the backend image, so it belongs to the backend's
# app user. Anything created here as root has to keep that owner, otherwise the
# backend cannot write its renders.
OWNER=$(stat -c '%u:%g' "$SEO_DIR")
mkdir -p "$SEO_DIR/galerie"

# Renders from the previous deployment reference the old hashed assets, so they
# are dropped: nginx falls back to the build output until the backend re-renders.
rm -f "$SEO_DIR/index.html" "$SEO_DIR/galerie/index.html" "$SEO_DIR"/galerie/page-*.html

# The backend renders on top of the deployed build (matching asset hashes).
# seo-template.html is the pristine copy with an empty #root; index.html is
# already prerendered and only serves as a fallback.
if [ -f "$HTML_DIR/seo-template.html" ]; then
  cp "$HTML_DIR/seo-template.html" "$SEO_DIR/template.html"
else
  cp "$HTML_DIR/index.html" "$SEO_DIR/template.html"
fi

chown -R "$OWNER" "$SEO_DIR"

exec /docker-entrypoint.sh nginx -g 'daemon off;'

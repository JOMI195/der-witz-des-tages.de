#!/bin/sh
# Renders an HTML and a JSON page per status in codes.txt, plus the error_page snippets.
set -eu

src=$1
pages=$2
conf=$3
mkdir -p "$pages" "$conf"
: > "$conf/errors-html.conf"
: > "$conf/errors-json.conf"

render() {
    awk -v code="$1" -v text="$2" -v refresh="$3" -v light="$src/logo-light.svg" -v dark="$src/logo-dark.svg" '
        /\{\{LOGO_LIGHT\}\}/ { while ((getline line < light) > 0) print line; close(light); next }
        /\{\{LOGO_DARK\}\}/ { while ((getline line < dark) > 0) print line; close(dark); next }
        /\{\{REFRESH\}\}/ { if (refresh != "") print "<meta http-equiv=\"refresh\" content=\"" refresh "\">"; next }
        { gsub(/\{\{CODE\}\}/, code); gsub(/\{\{TEXT\}\}/, text); print }
    ' "$src/error.html"
}

while IFS='|' read -r code text detail; do
    [ -n "$code" ] || continue
    # Outages are usually a deploy, so the page retries on its own.
    case $code in 502|503|504) refresh=10 ;; *) refresh= ;; esac
    render "$code" "$text" "$refresh" > "$pages/$code.html"
    printf '{"detail":"%s"}\n' "$detail" > "$pages/$code.json"
    # 404 stays with the SPA shell, which renders its own not-found page.
    [ "$code" = 404 ] || echo "error_page $code /__errors/$code.html;" >> "$conf/errors-html.conf"
    echo "error_page $code /__errors/$code.json;" >> "$conf/errors-json.conf"
done < "$src/codes.txt"

#!/bin/sh
logrotate -d /etc/logrotate.d/witz 2>&1 | grep "^error:" >&2
crond -b -l 8

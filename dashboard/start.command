#!/bin/bash
# macOS: a double click in Finder starts the dashboard and opens it in the browser.
cd "$(dirname "$0")" || exit 1
exec node server.js --open

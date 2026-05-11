#!/bin/bash

cd "$(dirname "$0")" || exit 1

HOUR=$(date +%-H)

if [ "$HOUR" -eq 7 ]; then
    STRATEGY="morning"
elif [ "$HOUR" -eq 12 ]; then
    STRATEGY="noon"
elif [ "$HOUR" -eq 18 ]; then
    STRATEGY="evening"
else
    echo "[$(date)] Unexpected hour: $HOUR. Exiting." >> bot.log
    exit 0
fi

echo "[$(date)] Triggering strategy: $STRATEGY" >> bot.log
uv run main.py "$STRATEGY" >> bot.log 2>&1

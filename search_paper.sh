#!/bin/bash

cd "$(dirname "$0")" || exit 1

uv run main.py >> bot.log 2>&1

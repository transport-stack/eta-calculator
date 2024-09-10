#!/bin/bash

# get script's path and cd into that, VM agnostic
SCRIPT_DIR=$( cd -- "$( dirname -- "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )
cd "$SCRIPT_DIR"/.. || exit
echo "current wd: $SCRIPT_DIR"

venv/bin/python -c "from modules.delete_stale_buses import driver_code; driver_code()"
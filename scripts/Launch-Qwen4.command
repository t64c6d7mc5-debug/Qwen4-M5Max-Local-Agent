#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec /usr/bin/python3 "$here/connect.py" --stage "${QWEN4_STAGE:-$HOME/Library/Application Support/Qwen4 M5Max Alpha}"

#!/bin/bash
set -e

# Apply reference solution patch to pallets/click
git apply /solution/patch.diff || patch -p1 < /solution/patch.diff

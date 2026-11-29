#!/bin/bash

# Ensure verifier log directory exists
mkdir -p /logs/verifier

# Copy feature tests into workspace
cp /tests/test_bearing_type.py /workspace/tests/test_bearing_type.py

# Run pytest on new feature tests and existing regression tests
cd /workspace
if pytest tests/test_bearing_type.py tests/test_basic.py -q; then
  echo 1 > /logs/verifier/reward.txt
  exit 0
else
  echo 0 > /logs/verifier/reward.txt
  exit 1
fi

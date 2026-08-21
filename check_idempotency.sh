#!/usr/bin/env bash
# Stage 5 checkpoint: fire two rapid POSTs and confirm they return the
# same report id (one file gets created, not two).
set -e

BASE_URL="${1:-http://localhost:8000}"

echo "POST #1:"
curl -s -X POST "$BASE_URL/reports"
echo
echo "POST #2 (should return the SAME id, with 200 not 201):"
curl -s -X POST "$BASE_URL/reports"
echo
echo "POST with force:true (should return a NEW id):"
curl -s -X POST "$BASE_URL/reports" -H "Content-Type: application/json" -d '{"force": true}'
echo

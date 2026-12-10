#!/bin/sh
set -e
cd "$(dirname "$0")/../.."
python3 evals/ab/pipeline.py run --config evals/ab/pipeline.example.json

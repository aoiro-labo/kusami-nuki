@echo off
cd /d "%~dp0..\.."
python evals\ab\pipeline.py run --config evals\ab\pipeline.example.json
pause

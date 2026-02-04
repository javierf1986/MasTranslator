# Quick script to run backend with proper Python path
Write-Host "🚀 Starting MasTranslator Backend..." -ForegroundColor Cyan

# Activate virtual environment and run as module
.\venv\Scripts\Activate.ps1
python -m backend.main

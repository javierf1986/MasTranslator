# MasTranslator Quick Start Script (Windows PowerShell)
# Run this script to set up and start the application

Write-Host "🚀 MasTranslator Setup" -ForegroundColor Cyan
Write-Host "=====================`n" -ForegroundColor Cyan

# Check Python
Write-Host "Checking Python..." -ForegroundColor Yellow
$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    Write-Host "❌ Python not found. Please install Python 3.10+ and try again." -ForegroundColor Red
    exit 1
}
Write-Host "✓ Python found: $($python.Version)" -ForegroundColor Green

# Check Node.js
Write-Host "Checking Node.js..." -ForegroundColor Yellow
$node = Get-Command node -ErrorAction SilentlyContinue
if (-not $node) {
    Write-Host "❌ Node.js not found. Please install Node.js 18+ and try again." -ForegroundColor Red
    exit 1
}
Write-Host "✓ Node.js found: $(node --version)" -ForegroundColor Green

# Check Ollama
Write-Host "Checking Ollama..." -ForegroundColor Yellow
$ollama = Get-Command ollama -ErrorAction SilentlyContinue
if (-not $ollama) {
    Write-Host "⚠ Ollama not found. Installing..." -ForegroundColor Yellow
    Write-Host "Please install Ollama from: https://ollama.ai" -ForegroundColor Yellow
    Write-Host "After installation, run this script again." -ForegroundColor Yellow
    exit 1
}
Write-Host "✓ Ollama found" -ForegroundColor Green

# Create .env file
Write-Host "`nSetting up environment..." -ForegroundColor Yellow
if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "✓ Created .env file" -ForegroundColor Green
} else {
    Write-Host "✓ .env file already exists" -ForegroundColor Green
}

# Create virtual environment
Write-Host "`nSetting up Python environment..." -ForegroundColor Yellow
if (-not (Test-Path "venv")) {
    python -m venv venv
    Write-Host "✓ Created virtual environment" -ForegroundColor Green
} else {
    Write-Host "✓ Virtual environment already exists" -ForegroundColor Green
}

# Activate venv and install dependencies
Write-Host "Installing Python dependencies..." -ForegroundColor Yellow
.\venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
Write-Host "✓ Python dependencies installed" -ForegroundColor Green

# Pull LLM model
Write-Host "`nChecking LLM model..." -ForegroundColor Yellow
$model = "qwen2.5:14b-instruct-q4_K_M"
Write-Host "Checking if model '$model' is available..." -ForegroundColor Yellow
$models = ollama list 2>$null | Select-String $model
if (-not $models) {
    Write-Host "Model not found. Pulling model (this may take a while)..." -ForegroundColor Yellow
    ollama pull $model
    Write-Host "✓ Model downloaded" -ForegroundColor Green
} else {
    Write-Host "✓ Model already available" -ForegroundColor Green
}

# Install frontend dependencies
Write-Host "`nSetting up frontend..." -ForegroundColor Yellow
Set-Location frontend
npm install
Write-Host "✓ Frontend dependencies installed" -ForegroundColor Green
Set-Location ..

Write-Host "`n✅ Setup Complete!" -ForegroundColor Green
Write-Host "`nTo start the application:" -ForegroundColor Cyan
Write-Host "1. Terminal 1 - Start backend:" -ForegroundColor White
Write-Host "   .\venv\Scripts\Activate.ps1" -ForegroundColor Gray
Write-Host "   python backend/main.py" -ForegroundColor Gray
Write-Host "`n2. Terminal 2 - Start frontend:" -ForegroundColor White
Write-Host "   cd frontend" -ForegroundColor Gray
Write-Host "   npm run dev" -ForegroundColor Gray
Write-Host "`n3. Open browser to: http://localhost:3000" -ForegroundColor White
Write-Host "`nOr run: .\start.ps1 to start both services" -ForegroundColor Yellow

#!/usr/bin/env pwsh

# Cricket Classifier - Quick Start Script
# This script sets up and starts both backend and frontend

Write-Host "🏏 Cricket Classifier - Personalized Coaching System" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Green
Write-Host ""

# Function to start backend
function Start-Backend {
    Write-Host "Starting Python Backend..." -ForegroundColor Cyan
    
    # Check if Python is available
    if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
        Write-Host "❌ Python not found. Please install Python 3.8+" -ForegroundColor Red
        exit 1
    }
    
    # Check if required packages are installed
    Write-Host "Checking Python dependencies..." -ForegroundColor Yellow
    python -m pip show flask | Out-Null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Installing Python dependencies..." -ForegroundColor Yellow
        python -m pip install -r requirements_personalization.txt
    }
    
    # Start the backend
    Write-Host "Starting Flask API server..." -ForegroundColor Green
    Start-Process python -ArgumentList "scripts/coach_api.py" -NoNewWindow
    Start-Sleep -Seconds 2
    
    Write-Host "✅ Backend started on http://localhost:5000/api" -ForegroundColor Green
}

# Function to start frontend
function Start-Frontend {
    Write-Host "Starting Next.js Frontend..." -ForegroundColor Cyan
    
    # Navigate to frontend directory
    Set-Location frontend/Gaara_Main
    
    # Check if dependencies are installed
    if (-not (Test-Path "node_modules")) {
        Write-Host "Installing Node.js dependencies..." -ForegroundColor Yellow
        npm install
    }
    
    # Start dev server
    Write-Host "Starting Next.js dev server..." -ForegroundColor Green
    npm run dev
}

# Menu
Write-Host "Choose an option:" -ForegroundColor Yellow
Write-Host "1. Start Backend (Python API)"
Write-Host "2. Start Frontend (Next.js)"
Write-Host "3. Start Both (recommended)"
Write-Host "4. Setup & Install Dependencies"
Write-Host ""
$choice = Read-Host "Enter choice (1-4)"

switch ($choice) {
    "1" {
        Start-Backend
    }
    "2" {
        Start-Frontend
    }
    "3" {
        # Start backend in new window
        Write-Host "Starting backend..." -ForegroundColor Green
        Start-Process powershell -ArgumentList "-NoExit", "-Command", "python scripts/coach_api.py" -NoNewWindow
        
        Start-Sleep -Seconds 3
        
        # Start frontend
        Start-Frontend
    }
    "4" {
        Write-Host "Installing dependencies..." -ForegroundColor Yellow
        
        # Backend dependencies
        Write-Host "Installing Python dependencies..." -ForegroundColor Cyan
        python -m pip install -r requirements_personalization.txt
        
        # Frontend dependencies
        Write-Host "Installing Node.js dependencies..." -ForegroundColor Cyan
        Set-Location frontend/Gaara_Main
        npm install
        
        Write-Host "✅ Dependencies installed!" -ForegroundColor Green
    }
    default {
        Write-Host "Invalid choice" -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "Next Steps:" -ForegroundColor Yellow
Write-Host "1. Ensure backend is running: python scripts/coach_api.py"
Write-Host "2. Ensure frontend is running: npm run dev (in frontend/Gaara_Main)"
Write-Host "3. Open http://localhost:3000/coach in your browser"
Write-Host "4. Use the dashboard to record predictions and get coaching feedback"

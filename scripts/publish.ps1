# Publish PaperTrail to GitHub
# Run after: gh auth login

$ErrorActionPreference = "Stop"

$env:Path = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" +
            [System.Environment]::GetEnvironmentVariable("Path", "User")

Push-Location $PSScriptRoot\..

gh auth status | Out-Null

$repoName = "papertrail"
$visibility = "public"

Write-Host "Creating GitHub repo and pushing..." -ForegroundColor Cyan

git branch -M main
gh repo create $repoName --source . --public --description "Smart Downloads organizer with dry-run preview and undo support" --push

$url = gh repo view --json url -q .url
Write-Host ""
Write-Host "Published: $url" -ForegroundColor Green

Pop-Location

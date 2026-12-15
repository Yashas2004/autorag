# Run inside a new folder that holds this script and CLAUDE.md:
#   powershell -ExecutionPolicy Bypass -File .\setup.ps1
$ErrorActionPreference = "Stop"
function Check($what) { if ($LASTEXITCODE -ne 0) { throw "$what failed" } }

if (Test-Path .git) { throw "This folder is already a git repo. Use a new folder." }
if (-not (Test-Path CLAUDE.md)) { throw "Put CLAUDE.md in this folder first." }
if (-not (git config --global user.name))  { throw 'Run: git config --global user.name "Your Name"' }
if (-not (git config --global user.email)) { throw 'Run: git config --global user.email "your GitHub email"' }

git init -b main; Check "git init"
New-Item -ItemType Directory -Force .claude | Out-Null

[IO.File]::WriteAllText("$PWD\.gitignore", ".env`n.venv/`n__pycache__/`ndata/`ncache/`n")
[IO.File]::WriteAllText("$PWD\.claude\settings.json", '{ "attribution": { "commit": "", "pr": "" } }')

# Backstop: strip Claude trailers even if the setting is ignored
$strip = "#!/bin/sh`nsed -i -e '/^Co-Authored-By: Claude/Id' -e '/^Claude-Session:/d' -e '/Generated with .*Claude Code/d' `"`$1`"`n"
[IO.File]::WriteAllText("$PWD\.git\hooks\commit-msg", $strip)

git add .; git commit -m "Project setup"; Check "first commit"
Write-Host "Done. Commits stay local until you push. Now run: claude"

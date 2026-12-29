<#
.SYNOPSIS
  Publish a static Papermorph site/ folder to GitHub Pages using git subtree split.
.DESCRIPTION
  Works with standard `repo` token scopes (no `workflow` scope needed).
  Commits must already exist on HEAD before running.
#>
param(
  [Parameter(Mandatory = $true)]
  [string]$RepoPath,

  [string]$Prefix = 'site',

  [string]$Branch = 'gh-pages',

  [string]$Remote = 'origin'
)

$ErrorActionPreference = 'Stop'
if (-not (Test-Path $RepoPath)) {
  Write-Error "Repository path not found: $RepoPath"
  exit 1
}

Push-Location $RepoPath
try {
  $sha = (git subtree split --prefix=$Prefix HEAD).Trim()
  if ($LASTEXITCODE -ne 0 -or -not $sha) {
    Write-Error "git subtree split failed for prefix '$Prefix'."
    exit 1
  }

  git push $Remote "${sha}:refs/heads/$Branch" --force
  if ($LASTEXITCODE -ne 0) {
    Write-Error "git push to $Remote $Branch failed."
    exit $LASTEXITCODE
  }

  Write-Host "PUBLISHED: $Prefix/ ($sha) -> $Remote/$Branch" -ForegroundColor Green
}
finally {
  Pop-Location
}

<#
.SYNOPSIS
  Synthesize dual Arabic narration voices (female + male) sequentially with retry protection against Edge TTS drops.
.DESCRIPTION
  Wraps Papermorph's tts.py via `uv run --with edge-tts` for every chapter across both Arabic voices.
  Runs strictly sequentially (never in parallel) to prevent Edge TTS rate-limit / WebSocket 1006 interruptions.
#>
param(
  [Parameter(Mandatory = $true)]
  [string]$BookRoot,

  [Parameter(Mandatory = $true)]
  [string]$Slug,

  [string[]]$Chapters = @(),

  [string]$FemaleVoice = 'ar-EG-SalmaNeural',

  [string]$MaleVoice = 'ar-SA-HamedNeural',

  [string]$PapermorphSkill = "$env:USERPROFILE\.agents\skills\papermorph",

  [int]$MaxRetries = 4
)

$ErrorActionPreference = 'Stop'
$ttsScript = Join-Path $PapermorphSkill 'scripts\tts.py'
if (-not (Test-Path $ttsScript)) {
  Write-Error "Papermorph tts.py not found at: $ttsScript"
  exit 1
}

$contentDir = Join-Path $BookRoot "content\$Slug"
if (-not (Test-Path $contentDir)) {
  Write-Error "Book content directory not found at: $contentDir"
  exit 1
}

if (-not $Chapters -or $Chapters.Count -eq 0) {
  $Chapters = @(
    Get-ChildItem -Path $contentDir -Directory -Filter 'ch*' |
      Sort-Object Name |
      ForEach-Object { $_.Name }
  )
}

if ($Chapters.Count -eq 0) {
  Write-Error "No chapters (ch*) found in: $contentDir"
  exit 1
}

$voices = @(
  @{ Lang = 'ar';   Voice = $FemaleVoice; Label = 'Female (ar)' },
  @{ Lang = 'ar-m'; Voice = $MaleVoice;   Label = 'Male (ar-m)' }
)

$succeeded = @()
$failed = @()

Push-Location $BookRoot
try {
  foreach ($ch in $Chapters) {
    $narrJson = Join-Path $contentDir "$ch\narration.ar.json"
    if (-not (Test-Path $narrJson)) {
      Write-Warning "Skipping $ch (missing $narrJson)"
      continue
    }

    foreach ($v in $voices) {
      $lang = $v.Lang
      $voiceName = $v.Voice
      $outDir = Join-Path $BookRoot "site\$Slug\$ch\audio\$lang"
      $ok = $false

      for ($attempt = 1; $attempt -le $MaxRetries; $attempt++) {
        Write-Host "[$(Get-Date -Format 'HH:mm:ss')] $ch | $lang ($voiceName) | attempt $attempt/$MaxRetries" -ForegroundColor Cyan
        & uv run --with edge-tts python $ttsScript $narrJson $outDir --voice $voiceName --lang $lang
        if ($LASTEXITCODE -eq 0) {
          $ok = $true
          $succeeded += "$ch/$lang"
          break
        }
        $waitSec = 3 * $attempt
        Write-Warning "$ch/$lang attempt $attempt failed (exit $LASTEXITCODE). Retrying in ${waitSec}s..."
        Start-Sleep -Seconds $waitSec
      }

      if (-not $ok) {
        $failed += "$ch/$lang"
        Write-Error "FAILED $ch/$lang after $MaxRetries attempts."
        exit 1
      }
    }
  }
}
finally {
  Pop-Location
}

Write-Host ""
Write-Host "DUAL_VOICE_SYNTH_COMPLETE: $($succeeded.Count) outputs succeeded, $($failed.Count) failed." -ForegroundColor Green

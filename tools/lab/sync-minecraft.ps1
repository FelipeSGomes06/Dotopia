$ErrorActionPreference = 'Stop'
$game = Join-Path $env:APPDATA '.minecraft'
$source = Join-Path $game 'config\dotopia.json'
$target = Join-Path $PSScriptRoot '..\..\run\config\dotopia.json'
$config = Get-Content -LiteralPath $source -Raw -Encoding UTF8 | ConvertFrom-Json
if (!$config.ponte.token -or $config.ponte.url -notlike 'https://*') {
    throw 'Confira a ponte do Dotopia no Minecraft instalado.'
}
# Keep the local Lab API independent of the installed game.
$config.port = 18766
$config.token = ''
if (Test-Path -LiteralPath $target) {
    $config.token = (Get-Content -LiteralPath $target -Raw -Encoding UTF8 | ConvertFrom-Json).token
}
foreach ($key in 'whisper_cli','model') {
    if (![IO.Path]::IsPathRooted($config.voice.$key)) {
        $config.voice.$key = Join-Path $game $config.voice.$key
    }
}
[IO.Directory]::CreateDirectory((Split-Path $target)) | Out-Null
[IO.File]::WriteAllText($target, ($config | ConvertTo-Json -Depth 10), [Text.UTF8Encoding]::new($false))

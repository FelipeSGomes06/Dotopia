# Phase 4 · T01 — tiny sheet library (System.Drawing). Dot-source it: . scripts/render/sheetlib.ps1
Add-Type -AssemblyName System.Drawing
$script:FT = New-Object System.Drawing.Font 'Segoe UI', 22, ([System.Drawing.FontStyle]::Bold)
$script:FS = New-Object System.Drawing.Font 'Segoe UI', 13
$script:FX = New-Object System.Drawing.Font 'Segoe UI', 11
$script:BG = [System.Drawing.Color]::FromArgb(28, 28, 36)

function New-Sheet([int]$w, [int]$h, [string]$title, [string]$subtitle) {
    $b = New-Object System.Drawing.Bitmap $w, $h
    $g = [System.Drawing.Graphics]::FromImage($b)
    $g.Clear($script:BG)
    $g.InterpolationMode = 'HighQualityBicubic'
    $g.TextRenderingHint = 'AntiAliasGridFit'
    $g.DrawString($title, $script:FT, [System.Drawing.Brushes]::White, 16, 10)
    if ($subtitle) { $g.DrawString($subtitle, $script:FS, [System.Drawing.Brushes]::Gainsboro, 18, 48) }
    return @{ b = $b; g = $g }
}

function Add-Img($s, [string]$path, [int]$x, [int]$y, [int]$w, [int]$h, [string]$label, [switch]$nearest) {
    if (Test-Path -LiteralPath $path) {
        $im = [System.Drawing.Image]::FromFile((Resolve-Path -LiteralPath $path).Path)
        if ($nearest) { $s.g.InterpolationMode = 'NearestNeighbor'; $s.g.PixelOffsetMode = 'Half' }
        $sc = [math]::Min($w / $im.Width, $h / $im.Height)
        $dw = [int]($im.Width * $sc); $dh = [int]($im.Height * $sc)
        $s.g.DrawImage($im, $x + [int](($w - $dw) / 2), $y + [int](($h - $dh) / 2), $dw, $dh)
        $im.Dispose()
        if ($nearest) { $s.g.InterpolationMode = 'HighQualityBicubic'; $s.g.PixelOffsetMode = 'Default' }
    } else {
        $s.g.DrawRectangle([System.Drawing.Pens]::DimGray, $x, $y, $w - 1, $h - 1)
        $s.g.DrawString("ausente: " + [IO.Path]::GetFileName($path), $script:FX, [System.Drawing.Brushes]::OrangeRed, $x + 4, $y + 4)
    }
    if ($label) {
        $s.g.FillRectangle((New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(170, 0, 0, 0))), $x, $y, $w, 22)
        $s.g.DrawString($label, $script:FX, [System.Drawing.Brushes]::White, $x + 4, $y + 2)
    }
}

function Add-Text($s, [string]$text, [int]$x, [int]$y, [string]$size = 'S', [string]$color = 'Gainsboro') {
    $f = @{ T = $script:FT; S = $script:FS; X = $script:FX }[$size]
    $br = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromName($color))
    $s.g.DrawString($text, $f, $br, $x, $y)
}

function Save-Sheet($s, [string]$path, [switch]$jpeg) {
    if ($jpeg) {
        $enc = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq 'image/jpeg' }
        $ep = New-Object System.Drawing.Imaging.EncoderParameters 1
        $ep.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter ([System.Drawing.Imaging.Encoder]::Quality), 86L
        $s.b.Save($path, $enc, $ep)
    } else { $s.b.Save($path) }
    $s.g.Dispose(); $s.b.Dispose()
}

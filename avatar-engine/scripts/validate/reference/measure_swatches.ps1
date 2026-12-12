# Phase 0 tool: measures colour swatch row in a reference screenshot.
# Usage: .\measure_swatches.ps1 -File references\original\ref_02_editor_shape_tab_sphere_white.png -Y 600
param([string]$File, [int]$Y)
Add-Type -AssemblyName System.Drawing
$b = [System.Drawing.Bitmap]::FromFile($File)
$prev = $false; $start = 0; $runs = New-Object System.Collections.ArrayList
for ($x = 0; $x -lt $b.Width; $x++) {
  $c = $b.GetPixel($x, $Y)
  $mx = [math]::Max($c.R, [math]::Max($c.G, $c.B)); $mn = [math]::Min($c.R, [math]::Min($c.G, $c.B))
  $on = (($mx - $mn) -gt 60) -or ((($c.R + $c.G + $c.B) / 3) -gt 200)
  if ($on -and -not $prev) { $start = $x }
  if ((-not $on) -and $prev) { [void]$runs.Add(@($start, ($x - 1))) }
  $prev = $on
}
foreach ($r in $runs) {
  if (($r[1] - $r[0]) -gt 15) {
    $cx = [int](($r[0] + $r[1]) / 2)
    # average a 5x5 patch at center
    $sr=0;$sg=0;$sb=0;$n=0
    for($dx=-2;$dx -le 2;$dx++){for($dy=-2;$dy -le 2;$dy++){$c=$b.GetPixel($cx+$dx,$Y+$dy);$sr+=$c.R;$sg+=$c.G;$sb+=$c.B;$n++}}
    "{0,4}-{1,4}: #{2:X2}{3:X2}{4:X2}" -f $r[0], $r[1], [int]($sr/$n), [int]($sg/$n), [int]($sb/$n)
  }
}
$b.Dispose()


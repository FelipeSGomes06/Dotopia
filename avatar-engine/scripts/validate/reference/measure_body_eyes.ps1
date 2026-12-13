# Phase 0 tool: measures body bbox and eye blobs (in units of body radius R) inside a region.
# Usage: .\measure_body_eyes.ps1 -File references\original\ref_02_editor_shape_tab_sphere_white.png -X0 170 -Y0 15 -X1 315 -Y1 160
param([string]$File, [int]$X0, [int]$Y0, [int]$X1, [int]$Y1)
# Measures the bright body blob and dark eye blobs inside a region.
Add-Type -AssemblyName System.Drawing
$b = [System.Drawing.Bitmap]::FromFile($File)
$bx0=9999;$by0=9999;$bx1=-1;$by1=-1
$dark = New-Object System.Collections.ArrayList
for ($y=$Y0; $y -le $Y1; $y++) { for ($x=$X0; $x -le $X1; $x++) {
  $c=$b.GetPixel($x,$y); $l=($c.R+$c.G+$c.B)/3
  if ($l -gt 120) { if($x -lt $bx0){$bx0=$x}; if($x -gt $bx1){$bx1=$x}; if($y -lt $by0){$by0=$y}; if($y -gt $by1){$by1=$y} }
}}
"body bbox: x[$bx0..$bx1] y[$by0..$by1]  w=$($bx1-$bx0+1) h=$($by1-$by0+1)"
$cx=($bx0+$bx1)/2; $cy=($by0+$by1)/2; $r=($bx1-$bx0+1)/2
# dark pixels strictly inside body circle (eyes)
$ex=@();
for ($y=$by0; $y -le $by1; $y++) { for ($x=$bx0; $x -le $bx1; $x++) {
  $dx=$x-$cx; $dy=$y-$cy; if (($dx*$dx+$dy*$dy) -lt (0.85*$r)*(0.85*$r)) {
    $c=$b.GetPixel($x,$y); if ((($c.R+$c.G+$c.B)/3) -lt 90) { $ex += ,@($x,$y) } } } }
$left = $ex | Where-Object { $_[0] -lt $cx + 0 } ;
# split into two clusters by x gap
$xs = $ex | ForEach-Object { $_[0] } | Sort-Object -Unique
$gapAt = $null; for($i=1;$i -lt $xs.Count;$i++){ if(($xs[$i]-$xs[$i-1]) -gt 2){ $gapAt=$xs[$i-1] } }
foreach ($side in @('L','R')) {
  $pts = if ($side -eq 'L') { $ex | Where-Object { $_[0] -le $gapAt } } else { $ex | Where-Object { $_[0] -gt $gapAt } }
  $px = $pts | ForEach-Object { $_[0] }; $py = $pts | ForEach-Object { $_[1] }
  $mx0=($px|Measure-Object -Minimum).Minimum; $mx1=($px|Measure-Object -Maximum).Maximum
  $my0=($py|Measure-Object -Minimum).Minimum; $my1=($py|Measure-Object -Maximum).Maximum
  $ecx=($mx0+$mx1)/2; $ecy=($my0+$my1)/2
  "eye $side bbox x[$mx0..$mx1] y[$my0..$my1] w=$($mx1-$mx0+1) h=$($my1-$my0+1) | center rel body: dx={0:N3}R dy={1:N3}R | w={2:N3}R h={3:N3}R" -f (($ecx-$cx)/$r), (($ecy-$cy)/$r), (($mx1-$mx0+1)/$r), (($my1-$my0+1)/$r)
}
$b.Dispose()


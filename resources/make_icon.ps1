# Generates resources/icon.ico (16/32/48/256 px) - a Michaelis-Menten
# saturation curve (velocity vs substrate concentration axes with a
# rectangular-hyperbola curve approaching its Vmax asymptote) icon for
# enzyme-fit.
# Re-run after changing colors below, then rebuild: packaging\build_exe.ps1

Add-Type -AssemblyName System.Drawing

$outDir = "C:\Users\Karen\Cloude-python\enzyme-fit\resources"
$sizes = 16, 32, 48, 256

$axisColor = [System.Drawing.ColorTranslator]::FromHtml("#0b3d2e")
$curveColor = [System.Drawing.ColorTranslator]::FromHtml("#1b9e77")
$asymptoteColor = [System.Drawing.ColorTranslator]::FromHtml("#8c2d8c")
$dotColor = [System.Drawing.ColorTranslator]::FromHtml("#8c2d8c")

function New-IconBitmap([int]$size) {
    $bmp = New-Object System.Drawing.Bitmap $size, $size
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.Clear([System.Drawing.Color]::Transparent)

    $originX = $size * 0.16
    $originY = $size * 0.84
    $topY = $size * 0.10
    $rightX = $size * 0.90

    $axisWidth = [Math]::Max(1.0, $size * 0.045)
    $axisPen = New-Object System.Drawing.Pen $axisColor, $axisWidth
    $axisPen.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
    $axisPen.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
    $axisPen.EndCap = [System.Drawing.Drawing2D.LineCap]::Round
    $g.DrawLine($axisPen, $originX, $originY, $originX, $topY)
    $g.DrawLine($axisPen, $originX, $originY, $rightX, $originY)

    # Vmax asymptote (dashed horizontal line near the top).
    $vmaxY = $size * 0.20
    if ($size -ge 32) {
        $asymWidth = [Math]::Max(1.0, $size * 0.02)
        $asymPen = New-Object System.Drawing.Pen $asymptoteColor, $asymWidth
        $asymPen.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dash
        $g.DrawLine($asymPen, $originX, $vmaxY, $rightX, $vmaxY)
    }

    # Michaelis-Menten saturation curve: v = Vmax * S / (Km + S), Km chosen
    # so the curve visibly bends and flattens within the plotted range.
    $curveWidth = [Math]::Max(1.2, $size * 0.06)
    $curvePen = New-Object System.Drawing.Pen $curveColor, $curveWidth
    $curvePen.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
    $curvePen.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
    $curvePen.EndCap = [System.Drawing.Drawing2D.LineCap]::Round

    $usableW = $rightX - $originX
    $usableH = $originY - $vmaxY
    $km = 0.18
    $n = 24
    $points = New-Object 'System.Collections.Generic.List[System.Drawing.PointF]'
    for ($i = 0; $i -le $n; $i++) {
        $t = $i / $n
        $s = 0.02 + 0.98 * $t
        $yNorm = $s / ($km + $s)
        $px = $originX + $usableW * $t
        $py = $originY - $usableH * $yNorm
        $points.Add((New-Object System.Drawing.PointF $px, $py))
    }
    $g.DrawCurve($curvePen, $points.ToArray())

    if ($size -ge 32) {
        $dotR = $size * 0.055
        $dotBrush = New-Object System.Drawing.SolidBrush $dotColor
        $lastPt = $points[$points.Count - 1]
        $g.FillEllipse($dotBrush, ($lastPt.X - $dotR / 2), ($lastPt.Y - $dotR / 2), $dotR, $dotR)
    }

    $g.Dispose()
    return $bmp
}

$pngBlobs = @()
foreach ($s in $sizes) {
    $bmp = New-IconBitmap $s
    $ms = New-Object System.IO.MemoryStream
    $bmp.Save($ms, [System.Drawing.Imaging.ImageFormat]::Png)
    $pngBlobs += ,@{ Size = $s; Bytes = $ms.ToArray() }
    $bmp.Dispose()
}

$icoPath = Join-Path $outDir "icon.ico"
$ms = New-Object System.IO.MemoryStream
$bw = New-Object System.IO.BinaryWriter($ms)

$bw.Write([UInt16]0)
$bw.Write([UInt16]1)
$bw.Write([UInt16]$pngBlobs.Count)

$headerSize = 6 + 16 * $pngBlobs.Count
$offset = $headerSize
foreach ($blob in $pngBlobs) {
    $wByte = if ($blob.Size -ge 256) { 0 } else { $blob.Size }
    $hByte = if ($blob.Size -ge 256) { 0 } else { $blob.Size }
    $bw.Write([byte]$wByte)
    $bw.Write([byte]$hByte)
    $bw.Write([byte]0)
    $bw.Write([byte]0)
    $bw.Write([UInt16]1)
    $bw.Write([UInt16]32)
    $bw.Write([UInt32]$blob.Bytes.Length)
    $bw.Write([UInt32]$offset)
    $offset += $blob.Bytes.Length
}
foreach ($blob in $pngBlobs) {
    $bw.Write($blob.Bytes)
}
$bw.Flush()

[System.IO.File]::WriteAllBytes($icoPath, $ms.ToArray())
$bw.Close()
$ms.Close()

"Saved: $icoPath ($([System.IO.File]::ReadAllBytes($icoPath).Length) bytes)"

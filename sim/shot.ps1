# Screenshot helper: maximises the first window whose title matches $Title,
# brings it to the front and saves a PNG of it.
param([string]$Title = "ModelSim", [string]$Out = "shot.png", [int]$Delay = 1500)
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System; using System.Runtime.InteropServices;
public class W32 {
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
}
"@
[W32]::SetProcessDPIAware() | Out-Null
$p = $null
for ($i = 0; $i -lt 40 -and -not $p; $i++) {
  $p = Get-Process | Where-Object { $_.MainWindowTitle -like "*$Title*" } | Select-Object -First 1
  if (-not $p) { Start-Sleep -Milliseconds 250 }
}
if (-not $p) { Write-Output "window not found"; exit 1 }
$h = $p.MainWindowHandle
[W32]::ShowWindow($h, 3) | Out-Null          # SW_MAXIMIZE
[W32]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds $Delay
$r = New-Object W32+RECT
[W32]::GetWindowRect($h, [ref]$r) | Out-Null
Add-Type -AssemblyName System.Windows.Forms
$wa = [System.Windows.Forms.Screen]::PrimaryScreen.WorkingArea   # excludes the taskbar
$x = [Math]::Max($r.L, $wa.Left); $y = [Math]::Max($r.T, $wa.Top)
$w = [Math]::Min($r.R, $wa.Right) - $x; $hgt = [Math]::Min($r.B, $wa.Bottom) - $y
$bmp = New-Object System.Drawing.Bitmap $w, $hgt
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($x, $y, 0, 0, $bmp.Size)
$bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
Write-Output "saved $Out ($w x $hgt)"

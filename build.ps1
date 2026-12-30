param([string]$Output = (Join-Path $PSScriptRoot 'dist'))
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression.FileSystem
$Output = [IO.Path]::GetFullPath($Output)
[IO.Directory]::CreateDirectory($Output) | Out-Null
$compiler = Join-Path ([Runtime.InteropServices.RuntimeEnvironment]::GetRuntimeDirectory()) 'csc.exe'
$package = Join-Path $Output 'CopyCat.payload.zip'
$exe = Join-Path $Output 'CopyCat VS.exe'
$source = Join-Path $Output 'CopyCat-VS-source.zip'
$release = Join-Path $Output 'CopyCat-VS-Windows-x64.zip'
# Explicit inputs: never package a local profile, audio file, cache or .git directory.
$licenses = @('NOTICE.txt','licenses/CMUdict.txt','licenses/Whisper.txt','licenses/Higgs-Audio-2.txt','licenses/Meta-Llama-3.txt','licenses/Meta-Use-Policy.txt','licenses/OmniVoice-code.txt')
$shared = $licenses + @('recording-script.txt','recording-script-hi.txt')
$icon = Join-Path $PSScriptRoot 'assets/copycat-vs.ico'
$app = $shared + @('assets/copycat-vs.ico','pyproject.toml','uv.lock','app/index.html','app/app.js','app/voice.py','app/models.py','app/engine.py','app/server.py')
function Write-Package([string]$path, [string[]]$files, [bool]$binary = $false) {
    $stream = [IO.File]::Create($path)
    try {
        $zip = [IO.Compression.ZipArchive]::new($stream, [IO.Compression.ZipArchiveMode]::Create)
        try {
            foreach ($name in $files) {
                $file = Join-Path $PSScriptRoot $name
                [IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip,$file,$name) | Out-Null
            }
            if ($binary) { [IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip,$exe,'CopyCat VS.exe') | Out-Null }
        } finally { $zip.Dispose() }
    } finally { $stream.Dispose() }
}
Add-Type -AssemblyName System.IO.Compression
Write-Package $package $app
try {
    & $compiler /nologo /target:exe /platform:x64 /optimize+ /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll "/win32icon:$icon" "/resource:$package,CopyCat.zip" "/out:$exe" (Join-Path $PSScriptRoot 'Launcher.cs')
    if ($LASTEXITCODE -ne 0) { throw 'Failed to compile CopyCat VS.' }
} finally { Remove-Item -LiteralPath $package }
Write-Package $source ($app + @('Launcher.cs','build.ps1','.gitignore','README.md','assets/copycat-vs.svg','assets/copycat-vs.png'))
Write-Package $release $shared $true
Get-FileHash -Algorithm SHA256 -Path $exe,$release,$source | Format-List Path,Hash

$ErrorActionPreference = 'Stop'
$sdk = 'C:\Users\User\AppData\Local\Android\Sdk'
$bt = Join-Path $sdk 'build-tools\36.1.0'
$jar = Join-Path $sdk 'platforms\android-36.1\android.jar'
$jdk = 'C:\Program Files\Java\jdk-21\bin'
$proj = 'D:\netbook\dock-station\phoneapp'
$build = Join-Path $proj 'build'

Remove-Item -Recurse -Force $build -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force (Join-Path $build 'classes'), (Join-Path $build 'dex') | Out-Null

& "$jdk\javac.exe" -source 11 -target 11 -cp $jar -d (Join-Path $build 'classes') (Join-Path $proj 'src\com\dockstation\menu\MainActivity.java')
if ($LASTEXITCODE -ne 0) { throw 'javac failed' }

$classFiles = @(Get-ChildItem (Join-Path $build 'classes') -Recurse -Filter *.class | ForEach-Object { $_.FullName })
& "$bt\d8.bat" --lib $jar --min-api 24 --output (Join-Path $build 'dex') @classFiles
if ($LASTEXITCODE -ne 0) { throw 'd8 failed' }

& "$bt\aapt2.exe" link -o (Join-Path $build 'base.apk') -I $jar --manifest (Join-Path $proj 'AndroidManifest.xml') --min-sdk-version 24 --target-sdk-version 36
if ($LASTEXITCODE -ne 0) { throw 'aapt2 failed' }

& "$jdk\jar.exe" uf (Join-Path $build 'base.apk') -C (Join-Path $build 'dex') classes.dex
if ($LASTEXITCODE -ne 0) { throw 'jar failed' }

$keystore = Join-Path $proj 'dock.keystore'
if (-not (Test-Path $keystore)) {
  & "$jdk\keytool.exe" -genkeypair -keystore $keystore -storepass dock1234 -keypass dock1234 -alias dock -keyalg RSA -keysize 2048 -validity 10000 -dname 'CN=Dock Station, OU=Dock, O=Dock, L=NA, S=NA, C=US'
  if ($LASTEXITCODE -ne 0) { throw 'keytool failed' }
}

& "$bt\apksigner.bat" sign --ks $keystore --ks-pass pass:dock1234 --key-pass pass:dock1234 --out (Join-Path $proj 'dock-menu.apk') (Join-Path $build 'base.apk')
if ($LASTEXITCODE -ne 0) { throw 'apksigner failed' }

& "$bt\apksigner.bat" verify (Join-Path $proj 'dock-menu.apk')
if ($LASTEXITCODE -ne 0) { throw 'verify failed' }
Get-Item (Join-Path $proj 'dock-menu.apk') | Select-Object FullName, Length

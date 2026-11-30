# D-222: a TEST code-signing certificate for Chuvadi's Windows installers, until the OV certificate arrives (Phase 2).
# Makes (or reuses) a self-signed certificate in your own certificate store, and writes its public part as a .cer
# so a test PC can trust it. Installers signed with it are for testing only: Windows SmartScreen still warns, and
# the MSIX installs only on a PC that trusts this .cer.
#
#   .\scripts\windows\new-test-certificate.ps1                       # prints the thumbprint
#   .\scripts\windows\new-test-certificate.ps1 -PfxPassword (Read-Host -AsSecureString) -PfxPath test.pfx
#
# The subject must equal the MSIX manifest's Publisher; build-installers.ps1 reads it from the certificate.
param(
    [string]$Subject = 'CN=Sthraas Intelligence Private Limited (TEST), O=Sthraas Intelligence Private Limited, C=IN',
    [string]$CerPath = (Join-Path $PSScriptRoot '..\..\dist\windows\Chuvadi-TEST-certificate.cer'),
    [string]$PfxPath,
    [securestring]$PfxPassword
)
$ErrorActionPreference = 'Stop'

$cert = Get-ChildItem Cert:\CurrentUser\My -CodeSigningCert |
        Where-Object { $_.Subject -eq $Subject -and $_.NotAfter -gt (Get-Date).AddDays(30) } |
        Sort-Object NotAfter -Descending | Select-Object -First 1
if (-not $cert) {
    $cert = New-SelfSignedCertificate -Type CodeSigningCert -Subject $Subject `
        -CertStoreLocation Cert:\CurrentUser\My -KeyAlgorithm RSA -KeyLength 3072 -HashAlgorithm SHA256 `
        -KeyExportPolicy Exportable -NotAfter (Get-Date).AddYears(2) `
        -TextExtension @('2.5.29.19={text}false')   # not a certificate authority
    Write-Host "Made a test certificate: $($cert.Subject)"
} else {
    Write-Host "Using the test certificate already here: $($cert.Subject)"
}

New-Item -ItemType Directory -Force -Path (Split-Path $CerPath) | Out-Null
Export-Certificate -Cert $cert -FilePath $CerPath -Type CERT | Out-Null
Write-Host "Public part (for test PCs to trust): $((Resolve-Path $CerPath).Path)"
if ($PfxPath) {
    if (-not $PfxPassword) { throw 'A .pfx needs -PfxPassword.' }
    Export-PfxCertificate -Cert $cert -FilePath $PfxPath -Password $PfxPassword | Out-Null
    Write-Host "Private copy (keep it private): $PfxPath"
}
Write-Host "Thumbprint: $($cert.Thumbprint)"
$cert.Thumbprint

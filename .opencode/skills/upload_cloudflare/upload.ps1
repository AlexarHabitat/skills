param([ValidateSet("open","status","upload","verify")][string]$Action="status",[string]$Project,[string]$Version,[string]$Zip)
$ErrorActionPreference="Stop"
$base="https://launchdesk.jingalexar.workers.dev"
$cred=Import-Clixml "$env:LOCALAPPDATA/LaunchDesk.xml"
$pw=$cred.GetNetworkCredential().Password
if($Action -eq "open"){
 Set-Clipboard -Value $pw
 Write-Host "Username desk. Password copied to clipboard."
 Start-Process $base
 return
}
$headers=@{"X-Desk"="1";Authorization="Basic "+[Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes("desk:$pw"))}
function Invoke-DeskApi($route,$options=@{}){
 Invoke-RestMethod "$base/api/$route" -Headers $headers -MaximumRedirection 0 @options
}
if($Action -eq "status"){Invoke-DeskApi storage;return}
if(!$Project.Trim() -or !$Version.Trim() -or $Project.Length -gt 100){throw "Specify project and version"}
$file=Get-Item -LiteralPath $Zip
if($file.Extension -ine ".zip" -or $file.Length -gt 52428800){throw "ZIP only, max 50 MiB"}
Add-Type -AssemblyName System.IO.Compression.FileSystem
$archive=[IO.Compression.ZipFile]::OpenRead($file.FullName)
try{
 if(!$archive.Entries.Count){throw "Empty ZIP"}
 foreach($entry in $archive.Entries){
 if($entry.FullName -match '(^|[\\/])(\.env(\..*)?|\.git|\.\.|id_rsa|[^/]+\.(pem|key|pfx))([\\/]|$)'){throw "Check sensitive or unsafe entry: $($entry.FullName)"}
 }
}finally{$archive.Dispose()}
$hash=(Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLower()
$state=Invoke-DeskApi state
$v=$state.value
if(!$v){$v=[pscustomobject]@{schema=1;projects=@();custom=@();accounts=@{};papers=@{};releases=@();metrics=@();signals=@();watch=@();log=@();rate=50}}
$p=@($v.projects | Where-Object name -CEQ $Project)
if($p.Count -gt 1){throw "Ambiguous project"}
$p=$p[0]
$today=Get-Date -Format yyyy-MM-dd
if(!$p){
 $p=[pscustomobject]@{id=[guid]::NewGuid().ToString();name=$Project;type="其他";stage="制作中";engine="待填写";version=$Version;art=4;budget=0;hours=0;cost=0;created=$today;updated=$today;files=@();brief="";link="";due=""}
 $v.projects=@($p)+$v.projects
}
$existing=@($p.files | Where-Object version -CEQ $Version)
if($Action -eq "upload"){
 if($existing.Count){throw "Version already exists"}
 $id=[guid]::NewGuid().ToString()
 $record=@{id=$id;version=$Version;name=$file.Name;size=$file.Length;date=$today;sha256=$hash}
 $p | Add-Member -Force NoteProperty files (@($record)+@($p.files | Where-Object {$_}))
 $p.version=$Version
 $p.updated=$today
 $body=[Text.Encoding]::UTF8.GetBytes((ConvertTo-Json -InputObject @{value=$v;rev=$state.rev} -Depth 100 -Compress))
 if($body.Length -gt 8388608){throw "Workspace too large"}
 Write-Host "Package ID $id"
 $null=Invoke-DeskApi "file/$id" @{Method="Put";InFile=$file.FullName;ContentType="application/zip"}
 $null=Invoke-DeskApi state @{Method="Put";Body=$body;ContentType="application/json"}
}else{
 if($existing.Count -ne 1 -or $existing[0].sha256 -ne $hash){throw "Missing or different package"}
 $id=$existing[0].id
}
$tmp=[IO.Path]::GetTempFileName()
try{
 Invoke-DeskApi "file/$id" @{OutFile=$tmp}
 if((Get-FileHash $tmp).Hash -ne $hash){throw "Download mismatch"}
 [pscustomobject]@{Project=$Project;Version=$Version;SHA256=$hash;Verified=$true;URL="$base/api/file/$id"}
}finally{Remove-Item -LiteralPath $tmp}

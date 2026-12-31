[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12
$src="https://github.com/Okxmir/YKW3-PC-Releases/releases/latest/download/Update.txt"
foreach($url in $src,($src+"?test=101"),$src.Replace("latest/download","download/v1.0.1")){
$r=[Net.HttpWebRequest]::Create($url)
$r.UserAgent="YKW3-PC-Launcher/1"; $r.CachePolicy=new-object System.Net.Cache.RequestCachePolicy([System.Net.Cache.RequestCacheLevel]::NoCacheNoStore)
$r.AllowAutoRedirect=$false
$response=$r.GetResponse()
$response.Headers['Date'];$response.Headers['Age'];$response.Headers['X-Cache']; $response.Headers['Location'].Split('?')[0];$response.Close()
}

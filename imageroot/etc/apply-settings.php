<?php
// Push the NS8 settings into FreshRSS, through its own configuration classes.
// Read from stdin by `php` inside the FreshRSS container, settings come as
// JSON in the NS8_SETTINGS variable. Prints what changed on stderr.
declare(strict_types=1);
require '/var/www/FreshRSS/cli/_cli.php';

$settings = json_decode((string) getenv('NS8_SETTINGS'), true, flags: JSON_THROW_ON_ERROR);

$system = FreshRSS_Context::systemConf();
$system->base_url = $settings['base_url'];
$system->api_enabled = $settings['api_enabled'];
$system->default_user = $settings['default_user'];
$system->mailer = $settings['smtp'] === null ? 'mail' : 'smtp';
if ($settings['smtp'] !== null) {
	$system->smtp = $settings['smtp'];
}
if (!$system->save()) {
	fail('Cannot save the FreshRSS system configuration');
}

// null means the admin group could not be read: keep the current flags
if ($settings['admins'] !== null) {
	$admins = array_map('strtolower', $settings['admins']);
	foreach (FreshRSS_user_Controller::listUsers() as $user) {
		FreshRSS_Context::initUser($user);
		if (!FreshRSS_Context::hasUserConf()) {
			continue;
		}
		$conf = FreshRSS_Context::userConf();
		$is_admin = in_array(strtolower($user), $admins, true);
		if ($conf->is_admin !== $is_admin) {
			$conf->is_admin = $is_admin;
			$conf->save();
			fwrite(STDERR, "FreshRSS user {$user}: is_admin=" . ($is_admin ? 'true' : 'false') . "\n");
		}
	}
}
done();

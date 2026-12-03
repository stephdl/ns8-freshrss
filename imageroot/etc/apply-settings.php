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

// null means the group could not be read: keep the current flags
$flags = [
	'is_admin' => $settings['admins'],
	'enabled' => $settings['allowed'],
];
$flags = array_map(fn($names) => $names === null ? null : array_map('strtolower', $names), $flags);
foreach (FreshRSS_user_Controller::listUsers() as $user) {
	FreshRSS_Context::initUser($user);
	if (!FreshRSS_Context::hasUserConf()) {
		continue;
	}
	$conf = FreshRSS_Context::userConf();
	$changed = false;
	foreach ($flags as $key => $names) {
		if ($names === null) {
			continue;
		}
		$value = in_array(strtolower($user), $names, true);
		if ($conf->$key !== $value) {
			$conf->_attribute($key, $value);
			$changed = true;
			fwrite(STDERR, "FreshRSS user {$user}: {$key}=" . ($value ? 'true' : 'false') . "\n");
		}
	}
	// No valid email in the directory: keep the one already in FreshRSS
	$email = trim($settings['emails'][strtolower($user)] ?? '');
	if (filter_var($email, FILTER_VALIDATE_EMAIL) !== false && $conf->mail_login !== $email) {
		$conf->mail_login = $email;
		$changed = true;
		fwrite(STDERR, "FreshRSS user {$user}: mail_login={$email}\n");
	}
	if ($changed && !$conf->save()) {
		fail("Cannot save the configuration of the FreshRSS user {$user}");
	}
}
done();

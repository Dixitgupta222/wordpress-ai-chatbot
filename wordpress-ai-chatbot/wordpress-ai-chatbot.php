<?php
/**
 * Plugin Name: WordPress AI Chatbot
 * Description: Initial foundation for the WordPress AI Chatbot plugin.
 * Version: 0.1.0
 * Requires at least: 6.5
 * Requires PHP: 8.1
 * Text Domain: wordpress-ai-chatbot
 * Domain Path: /languages
 *
 * @package WordPress_AI_Chatbot
 */

defined( 'ABSPATH' ) || exit;

define( 'WAC_VERSION', '0.1.0' );
define( 'WAC_PLUGIN_FILE', __FILE__ );
define( 'WAC_PLUGIN_DIR', plugin_dir_path( __FILE__ ) );
define( 'WAC_PLUGIN_URL', plugin_dir_url( __FILE__ ) );

/**
 * Register the activation hook without performing setup yet.
 *
 * @return void
 */
function wac_activate_plugin() {
	// Foundation only: no activation work is defined yet.
}
register_activation_hook( __FILE__, 'wac_activate_plugin' );

/**
 * Register the deactivation hook without performing teardown yet.
 *
 * @return void
 */
function wac_deactivate_plugin() {
	// Foundation only: no deactivation work is defined yet.
}
register_deactivation_hook( __FILE__, 'wac_deactivate_plugin' );

$wac_admin_file = WAC_PLUGIN_DIR . 'includes/class-wac-admin.php';
if ( is_readable( $wac_admin_file ) ) {
	require_once $wac_admin_file;

	if ( class_exists( 'WAC_Admin' ) ) {
		WAC_Admin::init();
	}
}

$wac_frontend_file = WAC_PLUGIN_DIR . 'includes/class-wac-frontend.php';
if ( is_readable( $wac_frontend_file ) ) {
	require_once $wac_frontend_file;

	if ( class_exists( 'WAC_Frontend' ) ) {
		WAC_Frontend::init();
	}
}

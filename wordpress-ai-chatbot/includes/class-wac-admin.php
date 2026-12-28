<?php
/**
 * WordPress admin settings page for the plugin.
 *
 * @package WordPress_AI_Chatbot
 */

defined( 'ABSPATH' ) || exit;

/**
 * Registers and renders the AI Chatbot settings page.
 */
final class WAC_Admin {
	/**
	 * WordPress option used to store chatbot settings.
	 *
	 * @var string
	 */
	private const OPTION_NAME = 'wac_settings';

	/**
	 * Defaults used before a setting has been saved.
	 *
	 * @var array<string, string>
	 */
	private const DEFAULT_SETTINGS = array(
		'enabled'        => '1',
		'chatbot_name'   => 'AI Chatbot',
		'welcome_message' => 'Hi! How can I help you today?',
		'primary_color'  => '#2271b1',
		'backend_url'    => 'http://localhost:8000',
	);

	/**
	 * Register admin hooks.
	 *
	 * @return void
	 */
	public static function init() {
		add_action( 'admin_menu', array( self::class, 'register_menu' ) );
		add_action( 'admin_init', array( self::class, 'register_settings' ) );
	}

	/**
	 * Add the top-level AI Chatbot menu.
	 *
	 * @return void
	 */
	public static function register_menu() {
		add_menu_page(
			esc_html__( 'AI Chatbot Settings', 'wordpress-ai-chatbot' ),
			esc_html__( 'AI Chatbot', 'wordpress-ai-chatbot' ),
			'manage_options',
			'wordpress-ai-chatbot',
			array( self::class, 'render_page' ),
			'dashicons-format-chat'
		);
	}

	/**
	 * Register the option, section, and fields with the Settings API.
	 *
	 * @return void
	 */
	public static function register_settings() {
		register_setting(
			'wac_settings_group',
			self::OPTION_NAME,
			array(
				'type'              => 'array',
				'default'           => self::DEFAULT_SETTINGS,
				'sanitize_callback' => array( self::class, 'sanitize_settings' ),
			)
		);

		add_settings_section(
			'wac_chatbot_settings_section',
			esc_html__( 'Chatbot Settings', 'wordpress-ai-chatbot' ),
			'__return_false',
			'wordpress-ai-chatbot'
		);

		add_settings_field(
			'wac_enabled',
			esc_html__( 'Chatbot status', 'wordpress-ai-chatbot' ),
			array( self::class, 'render_enabled_field' ),
			'wordpress-ai-chatbot',
			'wac_chatbot_settings_section'
		);

		add_settings_field(
			'wac_chatbot_name',
			esc_html__( 'Chatbot name', 'wordpress-ai-chatbot' ),
			array( self::class, 'render_chatbot_name_field' ),
			'wordpress-ai-chatbot',
			'wac_chatbot_settings_section'
		);

		add_settings_field(
			'wac_welcome_message',
			esc_html__( 'Welcome message', 'wordpress-ai-chatbot' ),
			array( self::class, 'render_welcome_message_field' ),
			'wordpress-ai-chatbot',
			'wac_chatbot_settings_section'
		);

		add_settings_field(
			'wac_primary_color',
			esc_html__( 'Primary color', 'wordpress-ai-chatbot' ),
			array( self::class, 'render_primary_color_field' ),
			'wordpress-ai-chatbot',
			'wac_chatbot_settings_section'
		);

		add_settings_field(
			'wac_backend_url',
			esc_html__( 'FastAPI backend URL', 'wordpress-ai-chatbot' ),
			array( self::class, 'render_backend_url_field' ),
			'wordpress-ai-chatbot',
			'wac_chatbot_settings_section'
		);
	}

	/**
	 * Validate and sanitize all submitted chatbot settings.
	 *
	 * @param mixed $input Raw settings submitted through options.php.
	 * @return array<string, string>
	 */
	public static function sanitize_settings( $input ) {
		$input = is_array( $input ) ? wp_unslash( $input ) : array();

		$chatbot_name = isset( $input['chatbot_name'] ) && is_scalar( $input['chatbot_name'] )
			? sanitize_text_field( (string) $input['chatbot_name'] )
			: '';

		$welcome_message = isset( $input['welcome_message'] ) && is_scalar( $input['welcome_message'] )
			? sanitize_textarea_field( (string) $input['welcome_message'] )
			: '';

		$primary_color = isset( $input['primary_color'] ) && is_string( $input['primary_color'] )
			? sanitize_hex_color( $input['primary_color'] )
			: false;

		$backend_url = isset( $input['backend_url'] ) && is_scalar( $input['backend_url'] )
			? self::sanitize_backend_url( (string) $input['backend_url'] )
			: self::DEFAULT_SETTINGS['backend_url'];

		return array(
			'enabled'         => isset( $input['enabled'] ) && in_array( $input['enabled'], array( '1', 1, true ), true ) ? '1' : '0',
			'chatbot_name'    => '' !== $chatbot_name ? $chatbot_name : self::DEFAULT_SETTINGS['chatbot_name'],
			'welcome_message' => '' !== $welcome_message ? $welcome_message : self::DEFAULT_SETTINGS['welcome_message'],
			'primary_color'   => $primary_color ? $primary_color : self::DEFAULT_SETTINGS['primary_color'],
			'backend_url'     => $backend_url,
		);
	}

	/**
	 * Validate and sanitize a backend base URL.
	 *
	 * @param string $url Submitted backend URL.
	 * @return string
	 */
	private static function sanitize_backend_url( $url ) {
		$url   = esc_url_raw( trim( $url ), array( 'http', 'https' ) );
		$parts = wp_parse_url( $url );

		if (
			! is_array( $parts ) ||
			empty( $parts['scheme'] ) ||
			empty( $parts['host'] ) ||
			! in_array( strtolower( $parts['scheme'] ), array( 'http', 'https' ), true ) ||
			isset( $parts['user'] ) ||
			isset( $parts['pass'] ) ||
			isset( $parts['query'] ) ||
			isset( $parts['fragment'] )
		) {
			return self::DEFAULT_SETTINGS['backend_url'];
		}

		return untrailingslashit( $url );
	}

	/**
	 * Render the settings page.
	 *
	 * @return void
	 */
	public static function render_page() {
		if ( ! current_user_can( 'manage_options' ) ) {
			wp_die( esc_html__( 'You do not have permission to access this page.', 'wordpress-ai-chatbot' ) );
		}

		?>
		<div class="wrap">
			<h1><?php esc_html_e( 'AI Chatbot Settings', 'wordpress-ai-chatbot' ); ?></h1>
			<?php settings_errors(); ?>
			<form action="options.php" method="post">
				<?php
				settings_fields( 'wac_settings_group' );
				do_settings_sections( 'wordpress-ai-chatbot' );
				submit_button( esc_html__( 'Save Settings', 'wordpress-ai-chatbot' ) );
				?>
			</form>
		</div>
		<?php
	}

	/**
	 * Read saved settings merged with defaults.
	 *
	 * @return array<string, string>
	 */
	private static function get_settings() {
		$settings = get_option( self::OPTION_NAME, self::DEFAULT_SETTINGS );

		return is_array( $settings )
			? array_merge( self::DEFAULT_SETTINGS, $settings )
			: self::DEFAULT_SETTINGS;
	}

	/**
	 * Render the enable/disable checkbox.
	 *
	 * @return void
	 */
	public static function render_enabled_field() {
		$settings = self::get_settings();
		?>
		<label for="wac-enabled">
			<input id="wac-enabled" type="checkbox" name="<?php echo esc_attr( self::OPTION_NAME ); ?>[enabled]" value="1" <?php checked( '1', (string) $settings['enabled'] ); ?> />
			<?php esc_html_e( 'Enable the chatbot', 'wordpress-ai-chatbot' ); ?>
		</label>
		<?php
	}

	/**
	 * Render the chatbot name input.
	 *
	 * @return void
	 */
	public static function render_chatbot_name_field() {
		$settings = self::get_settings();
		?>
		<input id="wac-chatbot-name" class="regular-text" type="text" name="<?php echo esc_attr( self::OPTION_NAME ); ?>[chatbot_name]" value="<?php echo esc_attr( $settings['chatbot_name'] ); ?>" />
		<?php
	}

	/**
	 * Render the welcome message textarea.
	 *
	 * @return void
	 */
	public static function render_welcome_message_field() {
		$settings = self::get_settings();
		?>
		<textarea id="wac-welcome-message" class="large-text" rows="3" name="<?php echo esc_attr( self::OPTION_NAME ); ?>[welcome_message]"><?php echo esc_textarea( $settings['welcome_message'] ); ?></textarea>
		<?php
	}

	/**
	 * Render the primary color picker.
	 *
	 * @return void
	 */
	public static function render_primary_color_field() {
		$settings = self::get_settings();
		?>
		<input id="wac-primary-color" type="color" name="<?php echo esc_attr( self::OPTION_NAME ); ?>[primary_color]" value="<?php echo esc_attr( $settings['primary_color'] ); ?>" />
		<?php
	}

	/**
	 * Render the FastAPI backend URL input.
	 *
	 * @return void
	 */
	public static function render_backend_url_field() {
		$settings = self::get_settings();
		?>
		<input id="wac-backend-url" class="regular-text code" type="url" name="<?php echo esc_attr( self::OPTION_NAME ); ?>[backend_url]" value="<?php echo esc_attr( $settings['backend_url'] ?? self::DEFAULT_SETTINGS['backend_url'] ); ?>" />
		<p class="description"><?php esc_html_e( 'The server-side FastAPI base URL used for chatbot requests.', 'wordpress-ai-chatbot' ); ?></p>
		<?php
	}
}

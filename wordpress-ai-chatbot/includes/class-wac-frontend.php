<?php
/**
 * Visitor-facing chatbot interface.
 *
 * @package WordPress_AI_Chatbot
 */

defined( 'ABSPATH' ) || exit;

/**
 * Enqueues and renders the frontend chatbot shell.
 */
final class WAC_Frontend {
	/**
	 * Default values matching the admin settings.
	 *
	 * @var array<string, string>
	 */
	private const DEFAULT_SETTINGS = array(
		'enabled'         => '1',
		'chatbot_name'    => 'AI Chatbot',
		'welcome_message' => 'Hi! How can I help you today?',
		'primary_color'   => '#2271b1',
		'backend_url'     => 'http://localhost:8000',
	);

	/**
	 * Register frontend hooks.
	 *
	 * @return void
	 */
	public static function init() {
		add_action( 'wp_enqueue_scripts', array( self::class, 'enqueue_assets' ) );
		add_action( 'wp_footer', array( self::class, 'render_chatbot' ) );
		add_action( 'wp_ajax_wac_chat_message', array( self::class, 'handle_chat_message' ) );
		add_action( 'wp_ajax_nopriv_wac_chat_message', array( self::class, 'handle_chat_message' ) );
	}

	/**
	 * Enqueue chatbot assets and pass safe settings to JavaScript.
	 *
	 * @return void
	 */
	public static function enqueue_assets() {
		if ( is_admin() ) {
			return;
		}

		$settings = self::get_settings();
		if ( '1' !== $settings['enabled'] ) {
			return;
		}

		wp_enqueue_style(
			'wac-chatbot',
			WAC_PLUGIN_URL . 'assets/css/chatbot.css',
			array(),
			WAC_VERSION
		);

		wp_enqueue_script(
			'wac-chatbot',
			WAC_PLUGIN_URL . 'assets/js/chatbot.js',
			array(),
			WAC_VERSION,
			true
		);

		wp_localize_script(
			'wac-chatbot',
			'wacChatbotSettings',
			array(
				'ajaxUrl'        => admin_url( 'admin-ajax.php' ),
				'nonce'          => wp_create_nonce( 'wac_chat_message' ),
				'chatbotName'    => $settings['chatbot_name'],
				'welcomeMessage' => $settings['welcome_message'],
				'errorMessage'   => __( 'The assistant is temporarily unavailable. Please try again later.', 'wordpress-ai-chatbot' ),
				'visitorLabel'   => __( 'You', 'wordpress-ai-chatbot' ),
				'assistantLabel' => __( 'Assistant', 'wordpress-ai-chatbot' ),
			)
		);
	}

	/**
	 * Validate a visitor message and proxy it to the configured FastAPI backend.
	 *
	 * The backend URL is read from the server-side WordPress option and is never
	 * accepted from the browser request.
	 *
	 * @return void
	 */
	public static function handle_chat_message() {
		if ( false === check_ajax_referer( 'wac_chat_message', 'nonce', false ) ) {
			wp_send_json_error(
				array( 'message' => __( 'Your session could not be verified. Please refresh the page and try again.', 'wordpress-ai-chatbot' ) ),
				403
			);
		}

		$settings = self::get_settings();
		if ( '1' !== $settings['enabled'] ) {
			wp_send_json_error(
				array( 'message' => __( 'The chatbot is currently unavailable.', 'wordpress-ai-chatbot' ) ),
				403
			);
		}

		if ( ! isset( $_POST['message'] ) || ! is_string( $_POST['message'] ) ) {
			wp_send_json_error(
				array( 'message' => __( 'Please enter a message.', 'wordpress-ai-chatbot' ) ),
				400
			);
		}

		$message = sanitize_textarea_field( wp_unslash( $_POST['message'] ) );
		if ( '' === trim( $message ) ) {
			wp_send_json_error(
				array( 'message' => __( 'Please enter a message.', 'wordpress-ai-chatbot' ) ),
				400
			);
		}

		if ( function_exists( 'mb_strlen' ) ) {
			$message_length = mb_strlen( $message, 'UTF-8' );
		} else {
			$message_length = preg_match_all( '/./us', $message );
		}

		if ( false === $message_length ) {
			wp_send_json_error(
				array( 'message' => __( 'Your message could not be read. Please try again.', 'wordpress-ai-chatbot' ) ),
				400
			);
		}

		if ( $message_length > 2000 ) {
			wp_send_json_error(
				array( 'message' => __( 'Your message is too long. Please keep it under 2000 characters.', 'wordpress-ai-chatbot' ) ),
				400
			);
		}

		$backend_url = self::sanitize_backend_url( $settings['backend_url'] );
		$body        = wp_json_encode( array( 'message' => $message ) );
		if ( false === $body ) {
			wp_send_json_error(
				array( 'message' => __( 'Your message could not be sent. Please try again.', 'wordpress-ai-chatbot' ) ),
				500
			);
		}

		$response = wp_remote_post(
			$backend_url . '/chat',
			array(
				'timeout'     => 130,
				'redirection'  => 0,
				'headers'     => array( 'Content-Type' => 'application/json' ),
				'body'        => $body,
				'data_format' => 'body',
			)
		);

		if ( is_wp_error( $response ) ) {
			wp_send_json_error(
				array( 'message' => __( 'The assistant is temporarily unavailable. Please try again later.', 'wordpress-ai-chatbot' ) ),
				502
			);
		}

		$status_code = wp_remote_retrieve_response_code( $response );
		if ( $status_code < 200 || $status_code >= 300 ) {
			wp_send_json_error(
				array( 'message' => __( 'The assistant is temporarily unavailable. Please try again later.', 'wordpress-ai-chatbot' ) ),
				502
			);
		}

		$backend_response = json_decode( wp_remote_retrieve_body( $response ), true );
		if (
			! is_array( $backend_response ) ||
			! isset( $backend_response['reply'] ) ||
			! is_string( $backend_response['reply'] ) ||
			'' === trim( $backend_response['reply'] )
		) {
			wp_send_json_error(
				array( 'message' => __( 'The assistant returned an invalid response. Please try again later.', 'wordpress-ai-chatbot' ) ),
				502
			);
		}

		wp_send_json_success( array( 'reply' => $backend_response['reply'] ) );
	}

	/**
	 * Render the chatbot launcher and dialog on enabled public pages.
	 *
	 * @return void
	 */
	public static function render_chatbot() {
		if ( is_admin() ) {
			return;
		}

		$settings = self::get_settings();
		if ( '1' !== $settings['enabled'] ) {
			return;
		}

		?>
		<div id="wac-chatbot" class="wac-chatbot" style="--wac-primary-color: <?php echo esc_attr( $settings['primary_color'] ); ?>;">
			<button
				type="button"
				class="wac-chatbot__launcher"
				aria-controls="wac-chatbot-window"
				aria-expanded="false"
				aria-haspopup="dialog"
			>
				<span aria-hidden="true" class="wac-chatbot__launcher-icon">●</span>
				<span><?php esc_html_e( 'Chat', 'wordpress-ai-chatbot' ); ?></span>
			</button>

			<section
				id="wac-chatbot-window"
				class="wac-chatbot__window"
				role="dialog"
				aria-labelledby="wac-chatbot-title"
				aria-modal="false"
				hidden
			>
				<header class="wac-chatbot__header">
					<h2 id="wac-chatbot-title" class="wac-chatbot__title"><?php echo esc_html( $settings['chatbot_name'] ); ?></h2>
					<button type="button" class="wac-chatbot__close" aria-label="<?php esc_attr_e( 'Close chatbot', 'wordpress-ai-chatbot' ); ?>">
						<span aria-hidden="true">&times;</span>
					</button>
				</header>

				<div
					class="wac-chatbot__messages"
					role="log"
					aria-live="polite"
					aria-relevant="additions text"
					aria-label="<?php esc_attr_e( 'Chat messages', 'wordpress-ai-chatbot' ); ?>"
				>
					<p class="wac-chatbot__message wac-chatbot__message--assistant"><?php echo esc_html( $settings['welcome_message'] ); ?></p>
				</div>

				<form class="wac-chatbot__form">
					<label class="wac-chatbot__visually-hidden" for="wac-chatbot-input">
						<?php esc_html_e( 'Your message', 'wordpress-ai-chatbot' ); ?>
					</label>
					<input
						id="wac-chatbot-input"
						class="wac-chatbot__input"
						type="text"
						maxlength="2000"
						autocomplete="off"
						placeholder="<?php esc_attr_e( 'Type a message…', 'wordpress-ai-chatbot' ); ?>"
					/>
					<button type="submit" class="wac-chatbot__send">
						<?php esc_html_e( 'Send', 'wordpress-ai-chatbot' ); ?>
					</button>
				</form>
			</section>
		</div>
		<?php
	}

	/**
	 * Read and normalize the existing chatbot option.
	 *
	 * @return array<string, string>
	 */
	private static function get_settings() {
		$stored_settings = get_option( 'wac_settings', array() );
		$settings        = is_array( $stored_settings )
			? array_merge( self::DEFAULT_SETTINGS, $stored_settings )
			: self::DEFAULT_SETTINGS;

		$chatbot_name = isset( $settings['chatbot_name'] ) && is_scalar( $settings['chatbot_name'] )
			? sanitize_text_field( (string) $settings['chatbot_name'] )
			: self::DEFAULT_SETTINGS['chatbot_name'];

		$welcome_message = isset( $settings['welcome_message'] ) && is_scalar( $settings['welcome_message'] )
			? sanitize_textarea_field( (string) $settings['welcome_message'] )
			: self::DEFAULT_SETTINGS['welcome_message'];

		$primary_color = isset( $settings['primary_color'] ) && is_string( $settings['primary_color'] )
			? sanitize_hex_color( $settings['primary_color'] )
			: false;

		$settings['backend_url'] = isset( $settings['backend_url'] ) && is_scalar( $settings['backend_url'] )
			? self::sanitize_backend_url( (string) $settings['backend_url'] )
			: self::DEFAULT_SETTINGS['backend_url'];

		return array(
			'enabled'         => isset( $settings['enabled'] ) && in_array( $settings['enabled'], array( '1', 1, true ), true ) ? '1' : '0',
			'chatbot_name'    => '' !== $chatbot_name ? $chatbot_name : self::DEFAULT_SETTINGS['chatbot_name'],
			'welcome_message' => '' !== $welcome_message ? $welcome_message : self::DEFAULT_SETTINGS['welcome_message'],
			'primary_color'   => $primary_color ? $primary_color : self::DEFAULT_SETTINGS['primary_color'],
			'backend_url'     => $settings['backend_url'],
		);
	}

	/**
	 * Validate a backend base URL before making a server-side request.
	 *
	 * @param string $url Backend URL from the WordPress option.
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
}

( function () {
	'use strict';

	document.addEventListener( 'DOMContentLoaded', function () {
		var root = document.getElementById( 'wac-chatbot' );
		if ( ! root ) {
			return;
		}

		var launcher = root.querySelector( '.wac-chatbot__launcher' );
		var chatWindow = root.querySelector( '.wac-chatbot__window' );
		var closeButton = root.querySelector( '.wac-chatbot__close' );
		var form = root.querySelector( '.wac-chatbot__form' );
		var input = root.querySelector( '.wac-chatbot__input' );
		var sendButton = root.querySelector( '.wac-chatbot__send' );
		var messages = root.querySelector( '.wac-chatbot__messages' );
		var title = root.querySelector( '.wac-chatbot__title' );
		var welcomeMessage = root.querySelector( '.wac-chatbot__message--assistant' );
		var settings = window.wacChatbotSettings || {};

		if ( ! launcher || ! chatWindow || ! closeButton || ! form || ! input || ! sendButton || ! messages || ! title || ! welcomeMessage ) {
			return;
		}

		var isSending = false;

		if ( settings.chatbotName ) {
			title.textContent = settings.chatbotName;
		}
		if ( settings.welcomeMessage ) {
			welcomeMessage.textContent = settings.welcomeMessage;
		}

		function openChat() {
			chatWindow.hidden = false;
			launcher.setAttribute( 'aria-expanded', 'true' );
			input.focus();
		}

		function closeChat() {
			chatWindow.hidden = true;
			launcher.setAttribute( 'aria-expanded', 'false' );
			launcher.focus();
		}

		function addMessage( message, type ) {
			var messageElement = document.createElement( 'p' );
			messageElement.className = 'wac-chatbot__message wac-chatbot__message--' + type;
			messageElement.textContent = message;
			messages.appendChild( messageElement );
			messages.scrollTop = messages.scrollHeight;
		}

		launcher.addEventListener( 'click', function () {
			if ( chatWindow.hidden ) {
				openChat();
			} else {
				closeChat();
			}
		} );

		closeButton.addEventListener( 'click', closeChat );

		document.addEventListener( 'keydown', function ( event ) {
			if ( 'Escape' === event.key && ! chatWindow.hidden ) {
				closeChat();
			}
		} );

		form.addEventListener( 'submit', async function ( event ) {
			event.preventDefault();
			if ( isSending ) {
				return;
			}

			var message = input.value.trim();
			if ( ! message ) {
				input.focus();
				return;
			}

			addMessage( message, 'visitor' );
			input.value = '';
			isSending = true;
			input.disabled = true;
			sendButton.disabled = true;
			form.setAttribute( 'aria-busy', 'true' );

			try {
				var requestBody = new URLSearchParams();
				requestBody.set( 'action', 'wac_chat_message' );
				requestBody.set( 'nonce', settings.nonce || '' );
				requestBody.set( 'message', message );

				var response = await fetch( settings.ajaxUrl, {
					method: 'POST',
					credentials: 'same-origin',
					headers: {
						'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8'
					},
					body: requestBody.toString()
				} );
				var result = await response.json();

				if ( ! response.ok || ! result.success || ! result.data || typeof result.data.reply !== 'string' ) {
					throw new Error( 'Chat request failed.' );
				}

				addMessage( result.data.reply, 'assistant' );
			} catch ( error ) {
				addMessage(
					settings.errorMessage || 'The assistant is temporarily unavailable. Please try again later.',
					'assistant'
				);
			} finally {
				isSending = false;
				input.disabled = false;
				sendButton.disabled = false;
				form.removeAttribute( 'aria-busy' );
				if ( chatWindow.hidden ) {
					launcher.focus();
				} else {
					input.focus();
				}
			}
		} );
	} );
}() );

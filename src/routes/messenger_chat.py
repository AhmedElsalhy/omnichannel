import hmac

from flask import Blueprint, request, Response, jsonify, current_app

from src.helpers.config import get_settings
from src.helpers.webhook_security import verify_meta_signature
from src.webhooks.messenger_webhook import process_messenger_message

messenger_chat_bp = Blueprint(
    "messenger",
    __name__,
    url_prefix="/messenger"
)


@messenger_chat_bp.route("/webhook", methods=["GET"])
def verify_webhook():
    verify_token = get_settings().META_VERIFY_TOKEN

    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    if (
        mode == "subscribe"
        and verify_token
        and token
        and hmac.compare_digest(token, verify_token)
        and challenge
    ):
        return Response(challenge, status=200, mimetype="text/plain")

    return Response("Forbidden", status=403)


@messenger_chat_bp.route("/webhook", methods=["POST"])
def receive_webhook():
    app_secret = get_settings().META_APP_SECRET
    if app_secret:
        if not verify_meta_signature(
            request.get_data(cache=True),
            request.headers.get("X-Hub-Signature-256"),
            app_secret,
        ):
            return jsonify({"received": False, "error": "Invalid signature"}), 403
    else:
        current_app.logger.warning(
            "META_APP_SECRET is not set; Messenger webhook signatures are not verified"
        )

    data = request.get_json(silent=True)

    if not data:
        return jsonify({
            "received": False,
            "error": "Invalid payload"
        }), 400

    if data.get("object") != "page":
        return jsonify({
            "received": True,
            "ignored": "not_page_event"
        }), 200

    try:
        result = process_messenger_message(data)
        return jsonify(result), 200

    except Exception:
        current_app.logger.exception(
            "Failed to process Messenger webhook"
        )
        return jsonify({
            "received": False,
            "error": "Failed to process Messenger webhook"
        }), 500

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from models.person import Person
from services.chatbot_service import get_chatbot_response, interpret_search_intent
from services.search_service import resolve_people, search_photos
from utils.decorators import current_user_id

chat_bp = Blueprint("chat", __name__, url_prefix="/api/chat")

MAX_RESULTS = 60


def _describe(people, year, keyword):
    parts = []
    if people:
        parts.append("of " + " and ".join(p.name for p in people))
    if keyword:
        parts.append(f"matching \"{keyword}\"")
    if year:
        parts.append(f"from {year}")
    return " ".join(parts)


@chat_bp.route("/ask", methods=["POST"])
@jwt_required()
def ask_assistant():
    """Answer a natural-language request. Search results come from the database, not the LLM.

    For share requests nothing is sent here: a `pending_action` is returned for the user to confirm.
    """
    user_id = current_user_id()
    data = request.get_json(silent=True) or {}
    query = (data.get("query") or "").strip()
    if not query:
        return jsonify({"error": "No query provided"}), 400

    known = Person.query.filter_by(user_id=user_id).order_by(Person.name).all()
    names = [p.name for p in known]
    intent = interpret_search_intent(query, names)
    action = intent["action"]

    response = {"intent": intent, "photos": [], "pending_action": None, "status": "success"}

    if action == "list_people":
        if not known:
            response["answer"] = "You haven't labeled anyone yet. Open a photo and name a face to get started."
        else:
            summary = ", ".join(f"{p.name} ({p.to_dict()['photo_count']})" for p in known)
            response["answer"] = f"You have {len(known)} people labeled: {summary}."
        response["people"] = [p.to_dict() for p in known]
        return jsonify(response), 200

    if action in ("search", "share"):
        people, missing = resolve_people(user_id, intent["people"])
        keyword = intent.get("keyword")
        # An unknown "name" may really be an event tag ("photos of Diwali").
        if missing and not keyword and len(missing) == 1 and search_photos(user_id, keyword=missing[0], limit=1):
            keyword, missing = missing[0], []
        if missing:
            hint = f" Known people: {', '.join(names)}." if names else " No one is labeled yet."
            response["answer"] = f"I couldn't find anyone named {', '.join(missing)} in your library.{hint}"
            return jsonify(response), 200

        photos = search_photos(user_id, [p.id for p in people], intent.get("year"), keyword)
        if not photos and keyword:
            # The keyword may not be in tags; retry without it rather than return nothing.
            photos = search_photos(user_id, [p.id for p in people], intent.get("year"))
            if photos:
                keyword = None
        desc = _describe(people, intent.get("year"), keyword)
        response["photos"] = [p.to_dict(include_faces=False) for p in photos[:MAX_RESULTS]]

        if not photos:
            response["answer"] = f"I couldn't find any photos {desc}.".replace("  ", " ")
            return jsonify(response), 200

        found = f"I found {len(photos)} photo{'s' if len(photos) != 1 else ''} {desc}".strip()
        if len(photos) > MAX_RESULTS:
            found += f" (showing the latest {MAX_RESULTS})"

        if action == "search":
            response["answer"] = found + "."
            return jsonify(response), 200

        # Share: work out the destination, falling back to the person's saved contact.
        method, recipient = intent.get("method"), intent.get("recipient")
        if not recipient and len(people) == 1:
            p = people[0]
            if method in (None, "email") and p.email:
                method, recipient = "email", p.email
            elif method in (None, "whatsapp") and p.phone:
                method, recipient = "whatsapp", p.phone
        if recipient and not method:
            method = "email" if "@" in recipient else "whatsapp"

        response["pending_action"] = {
            "method": method,
            "recipient": recipient,
            "photo_ids": [p.id for p in photos[:25]],
        }
        if recipient:
            channel = "email" if method == "email" else "WhatsApp"
            extra = " (the first 25)" if len(photos) > 25 else ""
            response["answer"] = f"{found}. Ready to send them{extra} by {channel} to {recipient} - confirm below."
        else:
            response["answer"] = f"{found}. Who should I send them to? Enter an email or WhatsApp number below."
        return jsonify(response), 200

    response["answer"] = get_chatbot_response(query, user_context=", ".join(names))
    return jsonify(response), 200

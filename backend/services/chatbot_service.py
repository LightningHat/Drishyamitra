"""Natural-language assistant.

Groq (Llama 3.3 70B) turns a request into a structured intent; the database answers it.
If no GROQ_API_KEY is configured, or Groq is unreachable, a rule-based parser is used
so search and sharing keep working offline.
"""
import json
import logging
import re

from flask import current_app, has_app_context

logger = logging.getLogger(__name__)

_client = None
_client_key = None

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"(?<!\d)\+?\d[\d\s-]{8,16}\d(?!\d)")
YEAR_RE = re.compile(r"\b(19[5-9]\d|20[0-9]\d)\b")

SHARE_WORDS = ("send", "share", "deliver", "forward", "mail ", "email", "whatsapp")
SEARCH_WORDS = ("show", "find", "search", "photos", "pictures", "pics", "images", "display", "get ")
PEOPLE_WORDS = ("who is", "who's", "who are", "people", "how many", "list", "everyone")

INTENT_PROMPT = """You convert a user's request about their photo library into JSON.
Known people in the library: {names}.
Return ONLY a JSON object with these keys:
  "action": one of "search", "share", "list_people", "none"
  "people": list of person names mentioned (use the known spelling when it matches)
  "year": a 4-digit year as an integer, or null
  "keyword": an event or tag word such as "diwali" or "beach", or null
  "method": "email", "whatsapp", or null
  "recipient": an email address or phone number to send to, or null
Use "share" when the user wants photos sent somewhere, "search" when they want to see photos,
"list_people" when they ask who is in their library, and "none" for small talk or help."""

CHAT_PROMPT = """You are Drishyamitra AI, a friendly assistant inside a photo management app.
The app automatically recognises faces, groups photos by person, and can send photos by email or WhatsApp.
People labeled in this user's library: {names}.
Users can ask things like "Show me photos of Priya", "Photos of Rohan from 2023",
"Send Priya's photos to priya@example.com" or "Who is in my photos?".
Answer briefly (2-3 sentences). Never invent photos or people."""


def _config(key, default=None):
    if has_app_context():
        return current_app.config.get(key, default)
    import os

    return os.getenv(key, default)


def _get_client():
    """Create the Groq client lazily; returns None if no API key is configured."""
    global _client, _client_key
    key = _config("GROQ_API_KEY")
    if not key:
        return None
    if _client is None or _client_key != key:
        from groq import Groq

        _client = Groq(api_key=key)
        _client_key = key
    return _client


def is_llm_available():
    return bool(_config("GROQ_API_KEY"))


def _match_known_names(query, known_names):
    q = query.lower()
    found = []
    # Longest names first so "Priya Sharma" wins over "Priya"
    for name in sorted(known_names, key=len, reverse=True):
        n = name.lower().strip()
        if n and re.search(r"(?<!\w)" + re.escape(n) + r"(?:'s)?(?!\w)", q):
            if not any(n in f.lower() for f in found):
                found.append(name)
    return found


def rule_based_intent(query, known_names):
    q = " " + query.lower() + " "
    email = EMAIL_RE.search(query)
    phone = PHONE_RE.search(query)
    year = YEAR_RE.search(query)

    method = None
    if "whatsapp" in q or (phone and not email):
        method = "whatsapp"
    elif email or "email" in q or "mail" in q or "gmail" in q:
        method = "email"

    people = _match_known_names(query, known_names)
    # Capitalised words after "of/for/with" that are not known people are still reported,
    # so "photos of Gandalf" says "not found" instead of returning everything.
    known_lower = {n.lower() for n in known_names} | {p.lower() for p in people}
    for m in re.finditer(r"\b(?:of|for|with|and)\s+([A-Z][\w-]+(?:\s+[A-Z][\w-]+)?)", query):
        cand = re.sub(r"'s$", "", m.group(1))
        if cand.lower() not in known_lower and not any(cand.lower() in k for k in known_lower):
            people.append(cand)
            known_lower.add(cand.lower())

    if any(w in q for w in SHARE_WORDS) or email or phone:
        action = "share"
    elif any(w in q for w in PEOPLE_WORDS) and not people:
        action = "list_people"
    elif people or year or any(w in q for w in SEARCH_WORDS):
        action = "search"
    else:
        action = "none"

    keyword = None
    m = re.search(r"\b(?:from|at|during)\s+(?:the\s+|my\s+|our\s+)?([a-z][a-z ]{2,30}?)(?:\s+(?:in\s+)?\d{4}|\s+(?:to|on|via|by|with|and|for)\b|[?.!,]|$)", query.lower())
    if m:
        candidate = m.group(1).strip()
        if candidate not in {n.lower() for n in known_names} and not candidate.isdigit():
            keyword = candidate

    recipient = email.group(0) if email else (re.sub(r"[\s-]", "", phone.group(0)) if phone else None)
    return {
        "action": action,
        "people": people,
        "year": int(year.group(0)) if year else None,
        "keyword": keyword,
        "method": method,
        "recipient": recipient,
        "source": "rules",
    }


def interpret_search_intent(user_query, known_names=()):
    """Return a structured intent dict for the query."""
    fallback = rule_based_intent(user_query, known_names)
    client = _get_client()
    if client is None:
        return fallback
    try:
        response = client.chat.completions.create(
            messages=[
                {"role": "system", "content": INTENT_PROMPT.format(names=", ".join(known_names) or "none")},
                {"role": "user", "content": user_query},
            ],
            model=_config("GROQ_MODEL", "llama-3.3-70b-versatile"),
            temperature=0,
            response_format={"type": "json_object"},
        )
        data = json.loads(response.choices[0].message.content)
    except Exception as exc:
        logger.warning("Groq intent parsing failed, using rules: %s", exc)
        return fallback

    intent = {
        "action": data.get("action") if data.get("action") in ("search", "share", "list_people", "none") else fallback["action"],
        "people": [p for p in (data.get("people") or []) if isinstance(p, str) and p.strip()],
        "year": data.get("year") if isinstance(data.get("year"), int) else fallback["year"],
        "keyword": data.get("keyword") or None,
        "method": data.get("method") if data.get("method") in ("email", "whatsapp") else fallback["method"],
        "recipient": data.get("recipient") or fallback["recipient"],
        "source": "llm",
    }
    # Names the rules spotted for sure (exact matches of known people) are always kept.
    for name in fallback["people"]:
        if name.lower() not in [p.lower() for p in intent["people"]]:
            intent["people"].append(name)
    return intent


def get_chatbot_response(user_query, user_context=""):
    """Free-form reply for small talk / help questions."""
    client = _get_client()
    if client is None:
        return (
            "I can find and share your photos. Try \"Show me photos of Priya\", "
            "\"Photos from 2023\", \"Who is in my photos?\" or "
            "\"Send Rohan's photos to rohan@example.com\"."
        )
    try:
        completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": CHAT_PROMPT.format(names=user_context or "none yet")},
                {"role": "user", "content": user_query},
            ],
            model=_config("GROQ_MODEL", "llama-3.3-70b-versatile"),
            temperature=0.6,
            max_tokens=300,
        )
        return completion.choices[0].message.content.strip()
    except Exception as exc:
        logger.error("Chatbot service error: %s", exc)
        return "I couldn't reach the AI service just now, but I can still search: try \"Show me photos of <name>\"."

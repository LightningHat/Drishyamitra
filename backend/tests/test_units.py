import io
from datetime import datetime

from PIL import Image

from services.ai_service import calculate_similarity
from services.chatbot_service import rule_based_intent
from services.image_utils import normalize_image


def test_similarity():
    assert abs(calculate_similarity([1, 0], [1, 0]) - 1) < 1e-9
    assert abs(calculate_similarity([1, 0], [0, 1])) < 1e-9
    assert calculate_similarity([0, 0], [1, 0]) == 0.0


def test_rule_intent():
    names = ["Priya", "Rohan", "Priya Sharma"]
    i = rule_based_intent("Show me photos of Priya Sharma from Diwali 2022", names)
    assert i["action"] == "search" and i["people"] == ["Priya Sharma"] and i["year"] == 2022
    assert i["keyword"] == "diwali"
    i = rule_based_intent("Find photos of Rohan and Priya from the product launch", names)
    assert set(i["people"]) == {"Rohan", "Priya"} and i["keyword"] == "product launch"
    i = rule_based_intent("email rohan's pics to a@b.co", names)
    assert i["action"] == "share" and i["method"] == "email" and i["recipient"] == "a@b.co"


def test_exif_orientation_and_date(tmp_path):
    img = Image.new("RGB", (200, 100), "red")
    exif = Image.Exif()
    exif[0x0112] = 6  # rotate 90 CW
    exif[306] = "2022:10:24 19:30:00"
    path = tmp_path / "x.jpg"
    img.save(path, exif=exif)
    w, h, taken = normalize_image(str(path))
    assert (w, h) == (100, 200)
    assert taken == datetime(2022, 10, 24, 19, 30)


def test_rule_intent_unknown_name_is_reported():
    i = rule_based_intent("Show photos of Gandalf", ["Priya"])
    assert i["people"] == ["Gandalf"]
    i = rule_based_intent("Show photos of Priya and Rohan", ["Priya", "Rohan"])
    assert i["people"] == ["Priya", "Rohan"]


def test_rule_intent_keyword_before_recipient():
    i = rule_based_intent("send photos of Sumit from the college fest to friend@example.com", ["Sumit"])
    assert i["keyword"] == "college fest" and i["recipient"] == "friend@example.com"

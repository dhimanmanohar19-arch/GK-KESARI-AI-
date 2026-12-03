Python

import os
import json
import re
import secrets

from flask import Flask, render_template, request, jsonify, session
from google import genai

# ---------------------------------
# FLASK APP
# ---------------------------------

app = Flask(__name__)

app.secret_key = (
    os.environ.get("FLASK_SECRET_KEY")
    or secrets.token_hex(32)
)

# ---------------------------------
# GEMINI API SETTINGS
# ---------------------------------

API_KEY = (
    os.environ.get("GEMINI_API_KEY")
    or os.environ.get("GOOGLE_API_KEY")
    or os.environ.get("Gemini API")
)

MODEL_NAME = "gemini-3.8-flash"

client = genai.Client(api_key=API_KEY) if API_KEY else None


# ---------------------------------
# HOME PAGE
# ---------------------------------

@app.route("/")
def home():
    return render_template("index.html")


# ---------------------------------
# HEALTH CHECK
# ---------------------------------

@app.route("/health")
def health():
    return jsonify({
        "status": "ok",
        "app": "GK Kesari",
        "gemini_configured": bool(client)
    })


# ---------------------------------
# CLEAN JSON RESPONSE
# ---------------------------------

def parse_json(text):
    text = text.strip()

    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)

    return json.loads(text)


# ---------------------------------
# GENERATE NEW GK QUESTION
# ---------------------------------

def generate_question(topic=""):

    if not client:
        raise ValueError("Gemini API Key सेट नहीं है।")

    old_questions = session.get("recent_questions", [])

    history = "\n".join(
        f"- {q}" for q in old_questions[-15:]
    )

    user_topic = topic.strip() or "भारत, विश्व, विज्ञान, इतिहास और भूगोल में से कोई नया विषय"

    for attempt in range(3):

        prompt = f"""
आप GK Kesari के लिए एक बुद्धिमान हिंदी GK शिक्षक हैं।

उपयोगकर्ता का विषय या अनुरोध:
{user_topic}

पहले पूछे गए प्रश्न:
{history if history else "अभी कोई पुराना प्रश्न नहीं है।"}

महत्वपूर्ण नियम:

1. हर बार एक बिल्कुल नया GK प्रश्न बनाएं।
2. पुराने प्रश्न को दोबारा न पूछें।
3. प्रश्न तथ्यात्मक और सही होना चाहिए।
4. चार विकल्प A, B, C और D दें।
5. केवल एक विकल्प सही हो।
6. उत्तर की हिंदी में सरल व्याख्या दें।
7. यदि विषय दिया गया है तो उसी विषय पर प्रश्न बनाएं।
8. अगर कोई विषय नहीं दिया गया है तो अलग-अलग GK विषय चुनें।
9. प्रश्न और विकल्प स्पष्ट हिंदी में लिखें।
10. अनुमान लगाकर गलत तथ्य न लिखें।

केवल इस JSON प्रारूप में जवाब दें:

{{
    "question": "यहाँ नया प्रश्न लिखें",
    "options": {{
        "A": "विकल्प A",
        "B": "विकल्प B",
        "C": "विकल्प C",
        "D": "विकल्प D"
    }},
    "answer": "A",
    "explanation": "सही उत्तर का सरल स्पष्टीकरण"
}}
"""

        if attempt > 0:
            prompt += "\nध्यान दें: पिछला बनाया गया प्रश्न दोहराया गया था। इस बार अनिवार्य रूप से अलग प्रश्न बनाएं।"

        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config={
                "response_mime_type": "application/json"
            }
        )

        if not response.text:
            raise ValueError("Gemini से खाली जवाब मिला।")

        result = parse_json(response.text)

        required = [
            "question",
            "options",
            "answer",
            "explanation"
        ]

        if not all(k in result for k in required):
            raise ValueError("प्रश्न का JSON प्रारूप गलत है।")

        if not all(
            k in result["options"]
            and isinstance(result["options"][k], str)
            and result["options"][k].strip()
            for k in ["A", "B", "C", "D"]
        ):
            raise ValueError("चारों विकल्प सही नहीं मिले।")

        answer = str(result["answer"]).strip().upper()

        if answer not in ["A", "B", "C", "D"]:
            raise ValueError("सही उत्तर का विकल्प गलत है।")

        question = str(result["question"]).strip()

        if not question:
            raise ValueError("प्रश्न खाली है।")

        normalized = " ".join(question.casefold().split())

        old_normalized = [
            " ".join(q.casefold().split())
            for q in old_questions
        ]

        if normalized in old_normalized:
            continue

        result["answer"] = answer

        old_questions.append(question)
        session["recent_questions"] = old_questions[-20:]
        session.modified = True

        return result

    raise ValueError(
        "नया प्रश्न नहीं बन पाया। कृपया दोबारा कोशिश करें।"
    )


# ---------------------------------
# NEW QUESTION API
# ---------------------------------

@app.route("/api/question", methods=["POST"])
def new_question():

    try:
        if not client:
            return jsonify({
                "error": "Gemini API Key सेट नहीं है।"
            }), 503

        data = request.get_json(silent=True) or {}

        topic = str(
            data.get("question")
            or data.get("topic")
            or ""
        ).strip()

        result = generate_question(topic)

        return jsonify(result), 200

    except Exception as e:
        print("QUESTION ERROR:", str(e))

        return jsonify({
            "error": "प्रश्न बनाने में समस्या हुई। दोबारा कोशिश करें।"
        }), 500


# ---------------------------------
# OPEN GK QUESTION ANSWER API
# ---------------------------------

@app.route("/api/ask", methods=["POST"])
def ask_question():

    try:
        if not client:
            return jsonify({
                "error": "Gemini API Key सेट नहीं है।"
            }), 503

        data = request.get_json(silent=True) or {}

        question = str(
            data.get("question")
            or data.get("message")
            or ""
        ).strip()

        if not question:
            return jsonify({
                "error": "कृपया अपना सवाल लिखें।"
            }), 400

        if len(question) > 4000:
            return jsonify({
                "error": "सवाल बहुत लंबा है।"
            }), 400

        prompt = f"""
आप GK Kesari के हिंदी AI शिक्षक हैं।

उपयोगकर्ता का सवाल:
{question}

निर्देश:
- सवाल का सीधा और सही जवाब दें।
- सरल और स्पष्ट हिंदी में समझाएं।
- भारत, विश्व, विज्ञान, इतिहास, भूगोल और सामान्य ज्ञान के सवालों का जवाब दें।
- अगर सवाल अस्पष्ट हो तो स्पष्टीकरण मांगें।
- गलत जानकारी न बनाएं।
- उत्तर को पढ़ने में आसान रखें।
"""

        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt
        )

        if not response.text:
            raise ValueError("AI से जवाब नहीं मिला।")

        return jsonify({
            "question": question,
            "answer": response.text.strip()
        }), 200

    except Exception as e:
        print("ASK ERROR:", str(e))

        return jsonify({
            "error": "जवाब देने में समस्या हुई। दोबारा कोशिश करें।"
        }), 500


# ---------------------------------
# RESET OLD QUESTION HISTORY
# ---------------------------------

@app.route("/api/reset", methods=["POST"])
def reset_questions():

    session.pop("recent_questions", None)

    return jsonify({
        "success": True,
        "message": "पुराने प्रश्नों की सूची साफ हो गई।"
    })


# ---------------------------------
# RUN SERVER
# ---------------------------------

if __name__ == "__main__":

    port = int(os.environ.get("PORT", 10000))

    app.run(
        host="0.0.0.0",
        port=port,
        debug=False
    )


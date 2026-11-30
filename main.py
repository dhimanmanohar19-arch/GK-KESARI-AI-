Python

import os
import json
from flask import Flask, render_template, request, jsonify
from google import genai

app = Flask(__name__)

API_KEY = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
client = genai.Client(api_key=API_KEY) if API_KEY else None

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/health")
def health():
    return jsonify({"status": "online", "app": "GK KESARI AI"})

@app.route("/api/question", methods=["POST"])
def get_question():
    if not client:
        return jsonify({"error": "Gemini API Key Render में सेट नहीं है"}), 500

    data = request.get_json(silent=True) or {}
    history = data.get("history", [])[-40:]
    topic = data.get("topic", "सामान्य ज्ञान")

    prompt = f"""
आप GK KESARI AI के हिंदी प्रश्न निर्माता हैं।

विषय: {topic}

एक नया, सही और तथ्यात्मक सामान्य ज्ञान MCQ बनाइए।
प्रश्न और विकल्प हिंदी में हों।
चार विकल्प A, B, C, D हों।
सिर्फ एक सही उत्तर हो।

इन पुराने प्रश्नों को बिल्कुल दोहराना नहीं:
{json.dumps(history, ensure_ascii=False)}

सिर्फ वैध JSON दीजिए। कोई अतिरिक्त टेक्स्ट नहीं।

JSON का प्रारूप:
{{
 "question": "प्रश्न",
 "options": {{
   "A": "विकल्प A",
   "B": "विकल्प B",
   "C": "विकल्प C",
   "D": "विकल्प D"
 }},
 "answer": "A",
 "explanation": "सही उत्तर का छोटा स्पष्टीकरण"
}}
"""

    try:
        response = client.models.generate_content(
            model="gemini-3.8-flash",
            contents=prompt,
            config={"response_mime_type": "application/json"}
        )

        result = json.loads(response.text.strip())

        if not all(k in result for k in ["question", "options", "answer", "explanation"]):
            raise ValueError("अधूरा प्रश्न मिला")

        if not all(k in result["options"] for k in ["A", "B", "C", "D"]):
            raise ValueError("चार विकल्प नहीं मिले")

        if result["answer"] not in ["A", "B", "C", "D"]:
            raise ValueError("सही उत्तर गलत है")

        return jsonify(result)

    except Exception as e:
        print("Gemini Error:", str(e))
        return jsonify({"error": "प्रश्न बनाने में समस्या हुई। दोबारा कोशिश करें।"}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)


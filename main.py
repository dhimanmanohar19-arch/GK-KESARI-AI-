

import os
import json

from flask import Flask, render_template, request, jsonify
from google import genai

app = Flask(__name__)

API_KEY = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")

client = genai.Client(api_key=API_KEY) if API_KEY else None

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




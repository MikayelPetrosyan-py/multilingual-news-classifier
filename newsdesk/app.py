"""Multilingual news classification web application."""

import logging
from threading import Lock

from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import RequestEntityTooLarge

from .i18n import LANGUAGES, STRINGS, topic_labels
from .model import NewsClassifier, is_configured, model_directory

log = logging.getLogger(__name__)

EXAMPLES = {
    "en": [
        ["City council approves new transit budget", "The city council voted on Tuesday to approve the annual budget. The mayor said the plan would fund new bus routes and improve public transport."],
        ["National team reaches tournament final", "The national football team secured a place in the final after winning the semifinal 2–0. The coach praised the players for their performance."],
        ["Museum opens exhibition of modern paintings", "A new exhibition of modern paintings opened at the city museum. The collection features work by local artists and will remain on display through June."],
    ],
    "ru": [
        ["Городской совет утвердил транспортный бюджет", "На заседании городской совет проголосовал за годовой бюджет. Мэр сообщил, что средства направят на новые автобусные маршруты."],
        ["Сборная вышла в финал турнира", "Футбольная сборная выиграла полуфинал со счётом 2:0. Тренер отметил хорошую игру команды перед решающим матчем."],
        ["В музее открылась выставка живописи", "Городской музей представил выставку современных картин местных художников. Экспозиция будет открыта до конца июня."],
    ],
    "hy": [
        ["Քաղաքային խորհուրդը հաստատեց բյուջեն", "Քաղաքային խորհուրդը քվեարկությամբ հաստատեց տարեկան բյուջեն։ Քաղաքապետը ներկայացրեց հանրային տրանսպորտի նոր երթուղիների ծրագիրը։"],
        ["Հավաքականը դուրս եկավ եզրափակիչ", "Ֆուտբոլի հավաքականը կիսաեզրափակչում հաղթեց երկու զրո հաշվով։ Մարզիչը գոհ էր թիմի խաղից։"],
        ["Թանգարանում բացվեց գեղանկարչության ցուցահանդես", "Քաղաքի թանգարանում բացվեց տեղացի նկարիչների ժամանակակից աշխատանքների ցուցահանդեսը։ Այն բաց կլինի մինչև հունիսի վերջ։"],
    ],
}


def language_code(value):
    return value if isinstance(value, str) and value in LANGUAGES else "en"


def create_app(model_path=None, classifier=None):
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 128 * 1024
    path = model_path if model_path is not None else model_directory()
    lock = Lock()
    instance = classifier

    def configured():
        return instance is not None or is_configured(path)

    def get_classifier():
        nonlocal instance
        if instance is None:
            with lock:
                if instance is None:
                    instance = NewsClassifier(path)
        return instance

    def classify(title, text, lang):
        title, text = title.strip(), text.strip()
        if not title and not text:
            raise ValueError("invalid")
        if len(title) > 256 or len(text) > 20000:
            raise ValueError("long")
        scores = get_classifier().predict("\n\n".join(part for part in (title, text) if part))
        labels = topic_labels(lang)
        ranked = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
        return {
            "category": ranked[0][0],
            "category_label": labels.get(ranked[0][0], ranked[0][0]),
            "scores": [{"category": label, "label": labels.get(label, label), "score": score}
                       for label, score in ranked],
        }

    @app.get("/health")
    def health():
        ready = configured()
        return jsonify({"status": "configured" if ready else "model_missing"}), 200 if ready else 503

    @app.post("/api/predict")
    def api_predict():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify({"error": "Expected a JSON object."}), 400
        title, text = payload.get("title", ""), payload.get("text", "")
        if not isinstance(title, str) or not isinstance(text, str):
            return jsonify({"error": "title and text must be strings."}), 400
        lang = language_code(payload.get("language", "en"))
        try:
            return jsonify(classify(title, text, lang))
        except ValueError as exc:
            if str(exc) in ("invalid", "long"):
                return jsonify({"error": STRINGS[lang][str(exc)]}), 400
            log.exception("Model configuration failed")
        except Exception:
            log.exception("Prediction failed")
        return jsonify({"error": STRINGS[lang]["unavailable"]}), 503

    @app.route("/", methods=["GET", "POST"])
    def home():
        lang = language_code(request.form.get("lang") if request.method == "POST" else request.args.get("lang"))
        title, text, result, error, status = "", "", None, None, 200
        if request.method == "POST":
            title, text = request.form.get("title", ""), request.form.get("text", "")
            try:
                result = classify(title, text, lang)
            except ValueError as exc:
                if str(exc) in ("invalid", "long"):
                    error, status = str(exc), 400
                else:
                    log.exception("Model configuration failed")
                    error, status = "unavailable", 503
            except Exception:
                log.exception("Prediction failed")
                error, status = "unavailable", 503
        return render_template(
            "index.html", lang=lang, languages=LANGUAGES, strings=STRINGS, topics=topic_labels(lang),
            locale_data={"strings": STRINGS, "topics": {code: topic_labels(code) for code in LANGUAGES},
                         "examples": EXAMPLES},
            title=title, text=text, result=result, error=error, configured=configured(),
        ), status

    @app.errorhandler(RequestEntityTooLarge)
    def too_large(_exc):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Request body is too large."}), 413
        return "Request body is too large.", 413

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)

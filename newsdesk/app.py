"""Multilingual news classification web application."""

import logging
import hashlib
import hmac
import os
import re
import secrets
import smtplib
import sqlite3
import time
from contextlib import contextmanager
from email.message import EmailMessage
from threading import Lock
from urllib.parse import urljoin

from flask import Flask, abort, flash, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.middleware.proxy_fix import ProxyFix

from .i18n import LANGUAGES, STRINGS, topic_labels
from .model import NewsClassifier, is_configured, model_directory

log = logging.getLogger(__name__)
GUEST_TRIAL_LIMIT = 4
EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")

AUTH_STRINGS = {
    "en": {
        "signup": "Create account", "login": "Sign in", "logout": "Sign out", "email": "Email",
        "password": "Password", "confirm_password": "Confirm password", "create_account": "Create account",
        "sign_in": "Sign in", "verification_sent": "Check your email for a verification link.",
        "verified": "Email verified. You can now sign in.", "invalid_email": "Enter a valid email address.",
        "weak_password": "Use a password with at least 10 characters.", "password_mismatch": "Passwords do not match.",
        "account_exists": "An account with this email already exists. Sign in or use another email.",
        "bad_login": "Email or password is incorrect.", "unverified": "Verify your email using the link we sent before signing in.",
        "mail_failed": "We could not send the verification email. Please try again later.",
        "invalid_link": "This verification link is invalid or expired. Register again to receive a new link.",
        "verify_subject": "Verify your Multilingual News Classifier account",
        "verify_body": "Welcome. Open this link to verify your email and activate your account:\n{link}\n\nThis link expires in 24 hours.",
        "trial_left": "Guest checks remaining: {count} of 4.", "trial_limit": "Your 4 guest checks are used. Create an account and verify your email to keep using the classifier.",
        "account_active": "Signed in as {email}. Your account has unlimited checks.",
        "email_verification": "Email verification", "verification_intro": "We sent a verification link to your email address. Open it to activate your account.",
        "password_hint": "At least 10 characters", "back_home": "Back to classifier", "csrf": "Your session expired. Refresh the page and try again.",
    },
    "ru": {
        "signup": "Создать аккаунт", "login": "Войти", "logout": "Выйти", "email": "Электронная почта",
        "password": "Пароль", "confirm_password": "Подтвердите пароль", "create_account": "Создать аккаунт",
        "sign_in": "Войти", "verification_sent": "Проверьте почту. Мы отправили ссылку для подтверждения.",
        "verified": "Электронная почта подтверждена. Теперь можно войти.", "invalid_email": "Введите действительный адрес электронной почты.",
        "weak_password": "Пароль должен содержать не менее 10 символов.", "password_mismatch": "Пароли не совпадают.",
        "account_exists": "Аккаунт с таким адресом уже существует. Войдите или укажите другой адрес.",
        "bad_login": "Неверная почта или пароль.", "unverified": "Подтвердите почту по ссылке из письма перед входом.",
        "mail_failed": "Не удалось отправить письмо. Попробуйте позже.",
        "invalid_link": "Ссылка недействительна или просрочена. Зарегистрируйтесь снова, чтобы получить новую ссылку.",
        "verify_subject": "Подтвердите аккаунт Multilingual News Classifier",
        "verify_body": "Добро пожаловать. Откройте ссылку, чтобы подтвердить почту и активировать аккаунт:\n{link}\n\nСсылка действует 24 часа.",
        "trial_left": "Осталось проверок без регистрации: {count} из 4.", "trial_limit": "Вы использовали 4 бесплатные проверки. Создайте аккаунт и подтвердите почту, чтобы продолжить.",
        "account_active": "Вы вошли как {email}. В аккаунте число проверок не ограничено.",
        "email_verification": "Подтверждение почты", "verification_intro": "Мы отправили ссылку на ваш адрес. Откройте её, чтобы активировать аккаунт.",
        "password_hint": "Не менее 10 символов", "back_home": "Вернуться к классификатору", "csrf": "Сеанс истёк. Обновите страницу и попробуйте снова.",
    },
    "hy": {
        "signup": "Ստեղծել հաշիվ", "login": "Մուտք գործել", "logout": "Ելք", "email": "Էլ․ փոստ",
        "password": "Գաղտնաբառ", "confirm_password": "Կրկնել գաղտնաբառը", "create_account": "Ստեղծել հաշիվ",
        "sign_in": "Մուտք գործել", "verification_sent": "Ստուգեք ձեր էլ․ փոստը՝ հաստատման հղումը գտնելու համար։",
        "verified": "Էլ․ փոստը հաստատված է։ Այժմ կարող եք մուտք գործել։", "invalid_email": "Մուտքագրեք վավեր էլ․ փոստի հասցե։",
        "weak_password": "Գաղտնաբառը պետք է լինի առնվազն 10 նիշ։", "password_mismatch": "Գաղտնաբառերը չեն համընկնում։",
        "account_exists": "Այս էլ․ փոստով հաշիվ արդեն կա։ Մուտք գործեք կամ նշեք այլ հասցե։",
        "bad_login": "Էլ․ փոստը կամ գաղտնաբառը սխալ է։", "unverified": "Մուտքից առաջ հաստատեք էլ․ փոստը՝ նամակում ստացած հղումով։",
        "mail_failed": "Չհաջողվեց ուղարկել հաստատման նամակը։ Փորձեք ավելի ուշ։",
        "invalid_link": "Հղումն անվավեր է կամ ժամկետանց։ Նոր հղում ստանալու համար գրանցվեք կրկին։",
        "verify_subject": "Հաստատեք Multilingual News Classifier-ի հաշիվը",
        "verify_body": "Բարի գալուստ։ Բացեք այս հղումը՝ էլ․ փոստը հաստատելու և հաշիվն ակտիվացնելու համար՝\n{link}\n\nՀղումը գործում է 24 ժամ։",
        "trial_left": "Հյուրի փորձերից մնացել է {count}՝ 4-ից։", "trial_limit": "Օգտագործել եք հյուրի 4 փորձերը։ Շարունակելու համար ստեղծեք հաշիվ և հաստատեք էլ․ փոստը։",
        "account_active": "Մուտք եք գործել որպես {email}։ Ձեր հաշվի փորձերը սահմանափակված չեն։",
        "email_verification": "Էլ․ փոստի հաստատում", "verification_intro": "Հաստատման հղումն ուղարկել ենք ձեր էլ․ փոստին։ Բացեք այն՝ հաշիվն ակտիվացնելու համար։",
        "password_hint": "Առնվազն 10 նիշ", "back_home": "Վերադառնալ դասակարգիչ", "csrf": "Նիստի ժամկետն ավարտվել է։ Թարմացրեք էջը և կրկին փորձեք։",
    },
}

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


def create_app(model_path=None, classifier=None, config=None):
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 128 * 1024
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY", "development-only-change-this-key"),
        APP_ENV=os.environ.get("APP_ENV", "development"),
        DATABASE=os.environ.get("NEWS_DB_PATH", "newsdesk.sqlite3"),
        PUBLIC_BASE_URL=os.environ.get("PUBLIC_BASE_URL", "http://localhost:5000"),
        GUEST_TRIAL_LIMIT=GUEST_TRIAL_LIMIT,
        MAIL_SUPPRESS_SEND=os.environ.get("MAIL_SUPPRESS_SEND", "0").lower() in ("1", "true", "yes"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "0").lower() in ("1", "true", "yes"),
        PERMANENT_SESSION_LIFETIME=60 * 60 * 24 * 30,
        TRUSTED_PROXY_HOPS=int(os.environ.get("TRUSTED_PROXY_HOPS", "0")),
    )
    if config:
        app.config.update(config)
    if app.config["APP_ENV"] == "production" and len(app.config["SECRET_KEY"]) < 32:
        raise RuntimeError("Set SECRET_KEY to at least 32 characters for production.")
    path = model_path if model_path is not None else model_directory()
    lock = Lock()
    instance = classifier

    def configured():
        return instance is not None or is_configured(path)

    @contextmanager
    def connect_db():
        database = app.config["DATABASE"]
        if database != ":memory:":
            os.makedirs(os.path.dirname(os.path.abspath(database)), exist_ok=True)
        connection = sqlite3.connect(database, timeout=15)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize_db():
        with connect_db() as connection:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    verified INTEGER NOT NULL DEFAULT 0,
                    created_at INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS email_verifications (
                    email TEXT PRIMARY KEY,
                    token_hash TEXT NOT NULL,
                    expires_at INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS guest_usage (
                    client_hash TEXT PRIMARY KEY,
                    used INTEGER NOT NULL DEFAULT 0
                );
            """)

    initialize_db()
    if app.config["TRUSTED_PROXY_HOPS"] > 0:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=app.config["TRUSTED_PROXY_HOPS"], x_proto=app.config["TRUSTED_PROXY_HOPS"])

    def current_user():
        user_id = session.get("user_id")
        if not user_id:
            return None
        with connect_db() as connection:
            user = connection.execute("SELECT id, email FROM users WHERE id = ? AND verified = 1", (user_id,)).fetchone()
        if user is None:
            session.pop("user_id", None)
        return user

    def client_hash():
        address = request.remote_addr or "unknown"
        return hmac.new(app.config["SECRET_KEY"].encode(), address.encode(), hashlib.sha256).hexdigest()

    def guest_uses():
        with connect_db() as connection:
            row = connection.execute("SELECT used FROM guest_usage WHERE client_hash = ?", (client_hash(),)).fetchone()
        return int(row["used"]) if row else 0

    def reserve_guest_attempt():
        key = client_hash()
        with connect_db() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute("SELECT used FROM guest_usage WHERE client_hash = ?", (key,)).fetchone()
            used = int(row["used"]) if row else 0
            if used >= app.config["GUEST_TRIAL_LIMIT"]:
                return False
            connection.execute(
                "INSERT INTO guest_usage (client_hash, used) VALUES (?, 1) "
                "ON CONFLICT(client_hash) DO UPDATE SET used = used + 1", (key,)
            )
            return True

    def refund_guest_attempt():
        with connect_db() as connection:
            connection.execute("UPDATE guest_usage SET used = MAX(0, used - 1) WHERE client_hash = ?", (client_hash(),))

    def csrf_token():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_urlsafe(32)
        return session["csrf_token"]

    @app.context_processor
    def inject_context():
        return {"csrf_token": csrf_token, "auth_strings": AUTH_STRINGS}

    @app.before_request
    def validate_csrf():
        if request.method == "POST" and not request.path.startswith("/api/"):
            token = request.form.get("csrf_token", "")
            if not token or not hmac.compare_digest(token, session.get("csrf_token", "")):
                abort(400, description=AUTH_STRINGS[language_code(request.values.get("lang"))]["csrf"])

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

    def classify_for_visitor(title, text, lang):
        # Invalid inputs and temporary model errors do not consume a guest check.
        _validate_article(title, text)
        if current_user():
            return classify(title, text, lang)
        if not reserve_guest_attempt():
            raise PermissionError("limit")
        try:
            return classify(title, text, lang)
        except Exception:
            refund_guest_attempt()
            raise

    def _validate_article(title, text):
        if not title.strip() and not text.strip():
            raise ValueError("invalid")
        if len(title.strip()) > 256 or len(text.strip()) > 20000:
            raise ValueError("long")

    def send_verification(email, token, lang):
        link = urljoin(app.config["PUBLIC_BASE_URL"].rstrip("/") + "/", url_for("verify_email", token=token, lang=lang).lstrip("/"))
        message = EmailMessage()
        message["Subject"] = AUTH_STRINGS[lang]["verify_subject"]
        message["From"] = os.environ.get("SMTP_FROM", os.environ.get("SMTP_USERNAME", ""))
        message["To"] = email
        message.set_content(AUTH_STRINGS[lang]["verify_body"].format(link=link))
        if app.config["MAIL_SUPPRESS_SEND"]:
            log.info("Verification email for %s: %s", email, link)
            return
        host = os.environ.get("SMTP_HOST", "")
        sender = message["From"]
        if not host or not sender:
            raise RuntimeError("SMTP_HOST and SMTP_FROM are required to send verification mail")
        port = int(os.environ.get("SMTP_PORT", "587"))
        username = os.environ.get("SMTP_USERNAME", "")
        password = os.environ.get("SMTP_PASSWORD", "")
        use_ssl = os.environ.get("SMTP_USE_SSL", "0").lower() in ("1", "true", "yes")
        smtp_class = smtplib.SMTP_SSL if use_ssl else smtplib.SMTP
        with smtp_class(host, port, timeout=15) as server:
            if not use_ssl and os.environ.get("SMTP_STARTTLS", "1").lower() not in ("0", "false", "no"):
                server.starttls()
            if username:
                server.login(username, password)
            server.send_message(message)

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
            return jsonify(classify_for_visitor(title, text, lang))
        except PermissionError:
            return jsonify({"error": AUTH_STRINGS[lang]["trial_limit"], "register_url": url_for("register", lang=lang)}), 429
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
                result = classify_for_visitor(title, text, lang)
            except PermissionError:
                error = "trial_limit"
                status = 429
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
            user=current_user(), guest_remaining=max(0, app.config["GUEST_TRIAL_LIMIT"] - guest_uses()),
        ), status

    @app.route("/register", methods=["GET", "POST"])
    def register():
        lang = language_code(request.values.get("lang"))
        error = None
        email = ""
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            confirmation = request.form.get("confirm_password", "")
            if not EMAIL_PATTERN.fullmatch(email) or len(email) > 254:
                error = "invalid_email"
            elif len(password) < 10:
                error = "weak_password"
            elif password != confirmation:
                error = "password_mismatch"
            else:
                token = secrets.token_urlsafe(32)
                try:
                    with connect_db() as connection:
                        existing = connection.execute("SELECT id, verified FROM users WHERE email = ?", (email,)).fetchone()
                        if existing and existing["verified"]:
                            error = "account_exists"
                        elif existing:
                            connection.execute("UPDATE users SET password_hash = ? WHERE email = ?", (generate_password_hash(password), email))
                        else:
                            connection.execute(
                                "INSERT INTO users (email, password_hash, verified, created_at) VALUES (?, ?, 0, ?)",
                                (email, generate_password_hash(password), int(time.time()))
                            )
                        if error:
                            return render_template("auth.html", mode="register", lang=lang, error=error, email=email), 200
                        connection.execute(
                            "INSERT OR REPLACE INTO email_verifications (email, token_hash, expires_at) VALUES (?, ?, ?)",
                            (email, hashlib.sha256(token.encode()).hexdigest(), int(time.time()) + 86400)
                        )
                    send_verification(email, token, lang)
                    flash(AUTH_STRINGS[lang]["verification_sent"], "success")
                    return redirect(url_for("verification_sent", lang=lang))
                except sqlite3.IntegrityError:
                    error = "account_exists"
                except Exception:
                    log.exception("Could not send registration verification email")
                    with connect_db() as connection:
                        connection.execute("DELETE FROM email_verifications WHERE email = ?", (email,))
                        connection.execute("DELETE FROM users WHERE email = ? AND verified = 0", (email,))
                    error = "mail_failed"
        return render_template("auth.html", mode="register", lang=lang, error=error, email=email), 200

    @app.get("/verification-sent")
    def verification_sent():
        lang = language_code(request.args.get("lang"))
        return render_template("auth.html", mode="sent", lang=lang, error=None, email="")

    @app.get("/verify/<token>")
    def verify_email(token):
        lang = language_code(request.args.get("lang"))
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        with connect_db() as connection:
            row = connection.execute(
                "SELECT email FROM email_verifications WHERE token_hash = ? AND expires_at >= ?",
                (token_hash, int(time.time()))
            ).fetchone()
            if row:
                connection.execute("UPDATE users SET verified = 1 WHERE email = ?", (row["email"],))
                connection.execute("DELETE FROM email_verifications WHERE email = ?", (row["email"],))
        if row:
            flash(AUTH_STRINGS[lang]["verified"], "success")
            return redirect(url_for("login", lang=lang))
        return render_template("auth.html", mode="invalid-link", lang=lang, error="invalid_link", email=""), 400

    @app.route("/login", methods=["GET", "POST"])
    def login():
        lang = language_code(request.values.get("lang"))
        error = None
        email = ""
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            with connect_db() as connection:
                user = connection.execute("SELECT id, password_hash, verified FROM users WHERE email = ?", (email,)).fetchone()
            if user and check_password_hash(user["password_hash"], password):
                if not user["verified"]:
                    error = "unverified"
                else:
                    session.clear()
                    session.permanent = True
                    session["user_id"] = user["id"]
                    session["csrf_token"] = secrets.token_urlsafe(32)
                    return redirect(url_for("home", lang=lang))
            else:
                error = "bad_login"
        return render_template("auth.html", mode="login", lang=lang, error=error, email=email), 200

    @app.post("/logout")
    def logout():
        session.clear()
        return redirect(url_for("home", lang=language_code(request.form.get("lang"))))

    @app.errorhandler(RequestEntityTooLarge)
    def too_large(_exc):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Request body is too large."}), 413
        return "Request body is too large.", 413

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)

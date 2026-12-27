import re
from urllib.parse import urlsplit

from newsdesk.app import EXAMPLES, create_app
from newsdesk.i18n import topic_labels


class StubClassifier:
    def predict(self, text):
        return {"sport": 0.8, "politics": 0.2}


def csrf(client):
    with client.session_transaction() as session:
        token = session.setdefault("csrf_token", "test-csrf-token")
    return token


def test_form_api_and_locales(tmp_path):
    app = create_app(classifier=StubClassifier(), config={"DATABASE": str(tmp_path / "users.sqlite3"), "SECRET_KEY": "test-secret"})
    client = app.test_client()
    assert client.get("/").status_code == 200
    assert "Multilingual News" in client.get("/").get_data(as_text=True)
    assert client.get("/?lang=ru").status_code == 200
    response = client.post("/api/predict", json={"text": "Football match", "language": "ru"})
    assert response.status_code == 200
    assert response.json["category"] == "sport"
    assert response.json["category_label"] == "Спорт"
    page = client.post("/", data={"title": "<script>alert(1)</script>", "text": "News", "lang": "en", "csrf_token": csrf(client)})
    assert page.status_code == 200
    assert "&lt;script&gt;" in page.get_data(as_text=True)
    assert client.get("/health").json["status"] == "configured"


def test_validation_and_missing_model(tmp_path):
    app = create_app(model_path=tmp_path, config={"DATABASE": str(tmp_path / "users.sqlite3"), "SECRET_KEY": "test-secret"})
    client = app.test_client()
    assert client.get("/health").status_code == 503
    assert client.post("/api/predict", json=[]).status_code == 400
    assert client.post("/api/predict", json={"text": 42}).status_code == 400
    assert client.post("/api/predict", json={"text": "  ", "language": []}).status_code == 400
    assert client.post("/api/predict", json={"title": "x" * 257}).status_code == 400
    assert client.post("/api/predict", json={"text": "news"}).status_code == 503
    assert client.post("/api/predict", data="x" * 140000, content_type="application/json").status_code == 413


def test_four_guest_checks_then_verified_email_account_is_unlimited(tmp_path, caplog):
    app = create_app(
        classifier=StubClassifier(),
        config={
            "DATABASE": str(tmp_path / "users.sqlite3"), "SECRET_KEY": "test-secret",
            "MAIL_SUPPRESS_SEND": True, "PUBLIC_BASE_URL": "https://news.example.test",
        },
    )
    client = app.test_client()
    for _ in range(4):
        assert client.post("/api/predict", json={"text": "A football report"}).status_code == 200
    limited = client.post("/api/predict", json={"text": "Another report"})
    assert limited.status_code == 429
    assert "/register" in limited.json["register_url"]

    register_page = client.get("/register?lang=hy")
    assert "Ստեղծել հաշիվ" in register_page.get_data(as_text=True)
    caplog.set_level("INFO", logger="newsdesk.app")
    response = client.post("/register", data={
        "csrf_token": csrf(client), "lang": "en", "email": "reader@example.com",
        "password": "a-long-test-password", "confirm_password": "a-long-test-password",
    })
    assert response.status_code == 302
    link = re.search(r"https://news\.example\.test/verify/[^\s]+", caplog.text).group(0)
    parsed_link = urlsplit(link)
    unverified_login = client.post("/login", data={
        "csrf_token": csrf(client), "email": "reader@example.com", "password": "a-long-test-password",
    })
    assert "Verify your email" in unverified_login.get_data(as_text=True)
    assert client.get(parsed_link.path + "?" + parsed_link.query).status_code == 302

    login_page = client.get("/login")
    assert login_page.status_code == 200
    login = client.post("/login", data={
        "csrf_token": csrf(client), "email": "reader@example.com", "password": "a-long-test-password",
    })
    assert login.status_code == 302
    account_home = client.get("/?lang=hy").get_data(as_text=True)
    assert "reader@example.com" in account_home
    assert "սահմանափակված չեն" in account_home
    assert client.post("/api/predict", json={"text": "Account prediction"}).status_code == 200


def test_form_requires_csrf_token(tmp_path):
    app = create_app(classifier=StubClassifier(), config={"DATABASE": str(tmp_path / "users.sqlite3"), "SECRET_KEY": "test-secret"})
    client = app.test_client()
    response = client.post("/", data={"text": "News", "lang": "en"})
    assert response.status_code == 400


def test_translation_and_examples_cover_topics():
    assert set(topic_labels("en")) == set(topic_labels("ru")) == set(topic_labels("hy"))
    assert len(topic_labels("en")) == 17
    assert all(len(examples) == 3 for examples in EXAMPLES.values())

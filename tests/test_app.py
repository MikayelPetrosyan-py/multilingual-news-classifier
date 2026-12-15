from newsdesk.app import EXAMPLES, create_app
from newsdesk.i18n import topic_labels


class StubClassifier:
    def predict(self, text):
        return {"sport": 0.8, "politics": 0.2}


def test_form_api_and_locales():
    client = create_app(classifier=StubClassifier()).test_client()
    assert client.get("/").status_code == 200
    assert "Multilingual News" in client.get("/").get_data(as_text=True)
    assert client.get("/?lang=ru").status_code == 200
    response = client.post("/api/predict", json={"text": "Football match", "language": "ru"})
    assert response.status_code == 200
    assert response.json["category"] == "sport"
    assert response.json["category_label"] == "Спорт"
    page = client.post("/", data={"title": "<script>alert(1)</script>", "text": "News", "lang": "en"})
    assert page.status_code == 200
    assert "&lt;script&gt;" in page.get_data(as_text=True)
    assert client.get("/health").json["status"] == "configured"


def test_validation_and_missing_model(tmp_path):
    client = create_app(model_path=tmp_path).test_client()
    assert client.get("/health").status_code == 503
    assert client.post("/api/predict", json=[]).status_code == 400
    assert client.post("/api/predict", json={"text": 42}).status_code == 400
    assert client.post("/api/predict", json={"text": "  ", "language": []}).status_code == 400
    assert client.post("/api/predict", json={"title": "x" * 257}).status_code == 400
    assert client.post("/api/predict", json={"text": "news"}).status_code == 503
    assert client.post("/api/predict", data="x" * 140000, content_type="application/json").status_code == 413


def test_translation_and_examples_cover_topics():
    assert set(topic_labels("en")) == set(topic_labels("ru")) == set(topic_labels("hy"))
    assert len(topic_labels("en")) == 17
    assert all(len(examples) == 3 for examples in EXAMPLES.values())

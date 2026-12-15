import pytest

from newsdesk.app import EXAMPLES
from newsdesk.model import NewsClassifier, is_configured, model_directory


@pytest.mark.skipif(not is_configured(model_directory()), reason="Download the model to run integration tests")
def test_pinned_model_multilingual_examples():
    model = NewsClassifier(model_directory())
    expected = ["politics", "sport", "arts, culture, entertainment and media"]
    for examples in EXAMPLES.values():
        for (title, text), category in zip(examples, expected):
            scores = model.predict(f"{title}\n\n{text}")
            assert max(scores, key=scores.get) == category

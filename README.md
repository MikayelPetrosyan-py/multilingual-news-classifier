# Multilingual News Classifier

Classify news articles by topic in English, Russian and Armenian. The application provides a responsive interface with light and dark themes, localized labels and a JSON API.

The classifier uses the pretrained [StaticKD IPTC model](https://huggingface.co/obikastanya/statickd-iptc). It assigns one of 17 top-level IPTC topics using a compact, locally executed model. The model was distilled from a multilingual news classifier. No article text is sent to a remote inference service.

## Quick start

Use Python 3.11 and create a virtual environment.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m newsdesk.model download
.\.venv\Scripts\python.exe -m newsdesk.app
```

Open `http://127.0.0.1:5000`. On macOS or Linux, use `.venv/bin/python` in place of the Windows executable. If the project bundle already contains `artifacts/statickd/`, skip the download step.

The download uses a pinned Hugging Face revision. The model files are excluded from Git and are loaded on the first prediction. Set `NEWS_MODEL_DIR` to use a different local copy of the full StaticKD model.

## Using the interface

Enter a headline, article text or both, then select **Classify article**. The result shows the leading topic and ranked scores. Expand the topic list to view all 17 scores.

The language selector changes the interface between English, Russian and Armenian. The theme button switches between light and dark mode. Both preferences are saved in the browser. The initial theme follows the operating system preference.

The model works best with news articles of sufficient length. Headlines and short texts can be less reliable. Scores are model estimates and have not been calibrated. The model always selects a topic, including for text outside the news domain.

## JSON API

Send a `POST` request to `/api/predict`. Supply `title`, `text` or both. The optional `language` field controls the language of display labels and accepts `en`, `ru` or `hy`.

```json
{
  "title": "National team reaches tournament final",
  "text": "The football team won its semifinal match.",
  "language": "en"
}
```

The response contains the canonical `category`, localized `category_label` and a ranked `scores` array. Scores range from 0 to 1. The headline limit is 256 characters and the text limit is 20,000 characters. The model uses the first 1,024 tokens.

`GET /health` returns the model configuration status. Invalid requests return 400, oversized requests return 413 and unavailable models return 503.

For a local WSGI server, use `waitress-serve --listen=127.0.0.1:8000 newsdesk.app:app` from the activated environment. Add HTTPS, authentication and rate limiting at the deployment boundary before exposing the service publicly.

## Evaluation

Run the evaluation command on a CSV with `title`, `text` and `category` columns. Category values must match the model's canonical IPTC labels. The aliases `culture` and `sports` are also accepted.

```powershell
.\.venv\Scripts\python.exe -m newsdesk.evaluate --data data/aravot_news.csv
```

The original 189-article Armenian dataset produced 73.5% accuracy with the full 17-topic output. The source's `culture` label is mapped to the broader arts and culture topic. This small, single-publisher evaluation does not establish performance on other sources or languages. The nine built-in English, Russian and Armenian examples are smoke tests, and are not an independent benchmark. See `reports/` for the evaluation matrix.

For deployment, evaluate on representative, independently labeled articles for each language and topic.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

The integration test runs when the model is present. Unit tests work without downloading it.

## Project layout

```text
newsdesk/          Inference, web application and evaluation
  templates/       HTML interface
  static/          Styles, theme and language controls
data/              Original source dataset
reports/           Recorded evaluation
tests/             Unit and integration tests
scripts/           Optional source collection
docs/legacy/       Original notebook and screenshot
artifacts/         Local model files, excluded from Git
```

The optional source collector requires `requirements-collect.txt`. Review the publisher's terms and permissions before collecting or redistributing articles.

## Model attribution

StaticKD is published by [obikastanya](https://huggingface.co/obikastanya/statickd-iptc) under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The model files are used unchanged. Its teacher is the [CLASSLA multilingual IPTC classifier](https://huggingface.co/classla/multilingual-IPTC-news-topic-classifier). See the model card for training details and limitations.

The original dataset was present in the source repository and comes from Aravot.am. The project is independent of the publisher. Verify rights before redistributing the article text.

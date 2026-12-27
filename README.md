# Multilingual News Classifier

Classify news articles by topic in English, Russian and Armenian. The application provides a responsive interface with light and dark themes, localized labels and a JSON API.

The classifier uses the pretrained [StaticKD IPTC model](https://huggingface.co/obikastanya/statickd-iptc). It assigns one of 17 top-level IPTC topics using a compact, locally executed model. The model was distilled from a multilingual news classifier. No article text is sent to a remote inference service.

## Temporary demo

[Open the temporary demo](https://allied-joins-trail-establish.trycloudflare.com).

This demo is served from the project owner's local computer through a [Cloudflare Quick Tunnel](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/). It is available only while the computer and tunnel are running, and the URL can change after a restart. Requests travel through Cloudflare, while model inference runs locally. Do not submit confidential text. Guest access allows four successful checks per public IP. Email-based account registration is currently unavailable until SMTP delivery is configured.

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

For a local WSGI server, use `waitress-serve --listen=127.0.0.1:8000 newsdesk.app:app` from the activated environment. The application includes email-verified accounts and a four-check guest quota. Put it behind HTTPS before exposing the service publicly.

## Server deployment and accounts

The Docker image installs the pinned model and runs the app with Waitress. Anonymous visitors can make four successful classifications per client IP. This quota is stored in SQLite and stays in effect until the database or secret key is replaced. Account holders have unlimited classifications. Registration asks for an email address and password, then sends a one-use verification link that expires after 24 hours. The SQLite database stores password hashes and verification-token hashes.

On a Linux server with Docker Compose, copy `.env.example` to `.env`, set a strong `SECRET_KEY`, the public HTTPS address, and the SMTP settings for the mailbox that will send verification messages. Generate a secret with `python3 -c 'import secrets; print(secrets.token_urlsafe(48))'`. Keep `.env` private and out of Git. The app container listens only on host loopback so it can sit behind a trusted HTTPS reverse proxy.

```sh
cp .env.example .env
docker compose up --build -d
docker compose logs -f news-classifier
```

Point the server's existing HTTPS proxy at `http://127.0.0.1:8000`. Forward the original client address and protocol in `X-Forwarded-For` and `X-Forwarded-Proto`. The Compose configuration trusts one proxy hop, so keep port 8000 bound to loopback. Set `PUBLIC_BASE_URL` to the public HTTPS origin so account verification emails contain the correct link. `COOKIE_SECURE=1` is enabled in Compose. The named `newsdesk-data` volume preserves accounts and guest usage across container updates. Back up this volume as part of the server's normal database backup process.

Example Nginx proxy location:

```nginx
location / {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

Configure TLS on the proxy before making the service public. A valid SMTP host, sender address and credentials are required for sign-up. If verification emails cannot be sent, registration returns an error and does not activate the account.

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

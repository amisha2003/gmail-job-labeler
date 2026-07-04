# Gmail job & interview labeler

A small personal automation agent that scans Gmail for job-application and interview-related emails and automatically labels them, so they're easy to find without manually sifting through your inbox.

Built as a learning project to get hands-on with OAuth2, the Gmail API, and LLM-based classification.

## What it does

- Connects to your Gmail account via the Gmail API (read + label-modify access only — never deletes, sends, or archives anything)
- Searches for recent emails matching job-related subject keywords
- Sends the sender and subject line of each match to Claude (Haiku) for classification into one of:
  - `interview` — a real interview scheduling/confirmation/follow-up
  - `job_related` — a real application, recruiter outreach, offer, or rejection
  - `none` — anything else, including marketing/course-promo emails that use similar language
- Applies a Gmail label (`Agent/Interview` or `Agent/Job-Related`) when confidence is high enough
- Only classifies subject + sender, never the email body — keeps sensitive content (OTPs, bank alerts, personal messages) from ever being sent to the classification API

## Project structure

```
gmail-job-labeler/
├── venv/                  # Python virtual environment (not committed)
├── credentials.json       # Google OAuth client credentials (not committed)
├── token.json             # Cached OAuth token after first login (not committed)
├── .env                   # Anthropic API key (not committed)
├── .gitignore
├── auth_test.py           # Gmail OAuth authentication
├── list_emails.py         # Fetch and parse Gmail messages
├── classify_emails.py     # Classification + labeling logic (main entry point)
└── README.md
```

## Setup

### 1. Prerequisites
- Python 3.9+ (3.11+ recommended)
- A Google account with Gmail
- An Anthropic API key ([console.anthropic.com](https://console.anthropic.com))

### 2. Clone/create the project and set up a virtual environment

```bash
cd gmail-job-labeler
python3 -m venv venv
source venv/bin/activate
pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib anthropic python-dotenv
```

### 3. Set up Google Cloud credentials

1. Create a project at [console.cloud.google.com](https://console.cloud.google.com)
2. Enable the **Gmail API** for that project
3. Configure the **OAuth consent screen**: External user type, add your own email as a test user
4. Create an **OAuth client ID** of type **Desktop app**
5. Download the resulting JSON and save it in the project root as `credentials.json`

### 4. Set up your Anthropic API key

Create a `.env` file in the project root:

```
ANTHROPIC_API_KEY=sk-ant-your-key-here
```

### 5. First run — authenticate

```bash
python3 auth_test.py
```

This opens a browser consent screen the first time. Approve access, and a `token.json` file will be created so future runs don't require re-login. Since the app is unverified (personal use, not published), Google will show an "unverified app" warning — click **Advanced → Go to [app name] (unsafe)** to proceed; this is expected for a personal project.

## Usage

Run the classifier:

```bash
python3 classify_emails.py
```

This searches Gmail for recent messages matching job-related subject keywords, classifies each one, and applies labels where confidence is high enough. Check your Gmail sidebar afterward for the `Agent/Interview` and `Agent/Job-Related` labels.

### Adjusting the search window

By default the query searches recent messages matching subject keywords. To scope to a specific time window (e.g. weekly runs), the query includes Gmail's `newer_than:` operator:

```python
query='subject:(interview OR application OR recruiter OR position OR offer) newer_than:7d'
```

Adjust `7d` to whatever window fits your run schedule (`newer_than:30d` for monthly, etc.).

## Design decisions worth knowing

- **Subject + sender only, never body content.** This was a deliberate privacy choice — enough signal for classification, without exposing OTPs, bank details, or personal email content to any external API.
- **No sender denylist.** Early versions experimented with blocking specific sender patterns before classification, but this risks silently hiding a real recruiter email if a pattern ever overlaps. Instead, the classification prompt itself is tuned to be skeptical of generic "your application has been approved" language from course/certification marketing senders — every email still goes through classification and is visible in the output.
- **Confidence threshold (0.6 default).** Labels are only applied above this threshold; lower-confidence classifications are shown in the output but left unlabeled, so nothing gets mislabeled based on a weak signal.
- **Additive labeling only.** The `apply_label` function uses Gmail's `addLabelIds`, which only adds a label — it never removes labels you've applied manually.

## Known limitations / not yet built

- No deduplication — running the script twice on overlapping time windows will reclassify and re-attempt labeling on the same emails (harmless since Gmail won't duplicate an existing label, but wasteful on API calls). A SQLite-based "already processed" tracker is a planned next step.
- No feedback loop — if you manually correct a label in Gmail, the classifier doesn't learn from that yet.
- No scheduling — currently run manually; cron or launchd (macOS) can automate this once the classifier's accuracy is trusted.
- Outlook/Microsoft Graph support not built — Gmail only for now.
- No handling for Gmail API pagination — if a single run matches more than `max_results` emails, only the first page is processed.

## Cost

Uses Claude Haiku, the cheapest Claude model, on very short prompts (just a sender + subject line per call) — realistically a fraction of a cent per email classified. Anthropic API accounts get a small free credit on signup, which comfortably covers testing and regular personal use at this volume.

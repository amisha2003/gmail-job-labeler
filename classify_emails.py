import os
import json
from dotenv import load_dotenv
from anthropic import Anthropic
from auth_test import get_gmail_service
from list_emails import list_recent_messages, get_message_details

load_dotenv()

client = Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))

CLASSIFICATION_PROMPT = """You are classifying an email for a job seeker based only on its sender and subject line.

Classify into exactly one of these categories:
- "interview" — about scheduling, confirming, rescheduling, or following up on a real job interview with a specific company
- "job_related" — about a real job application, recruiter outreach, offer, rejection, or hiring process, with a specific company or role mentioned or implied
- "none" — anything else, including marketing emails, course/certification promotions, and generic "your application has been approved/shortlisted" messages that don't name a specific real company or role

Be skeptical of generic phrases like "your application has been approved," "shortlisted," or "great news" when the sender is a certification/training/mentorship business rather than an actual employer, or when no specific company or role is mentioned. These are usually marketing, not real hiring communication.

Respond with ONLY valid JSON, no other text: {{"category": "...", "confidence": 0.0-1.0}}

Sender: {sender}
Subject: {subject}"""


def classify_email(sender, subject):
    prompt = CLASSIFICATION_PROMPT.format(sender=sender, subject=subject)

    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=100,
        messages=[{"role": "user", "content": prompt}]
    )

    raw_text = response.content[0].text.strip()

    if raw_text.startswith('```'):
        raw_text = raw_text.split('```')[1]
        if raw_text.startswith('json'):
            raw_text = raw_text[4:]
        raw_text = raw_text.strip()

    try:
        result = json.loads(raw_text)
        return result
    except json.JSONDecodeError:
        print(f"  (couldn't parse response: {raw_text})")
        return {"category": "none", "confidence": 0.0}


def get_or_create_label(service, label_name):
    labels = service.users().labels().list(userId='me').execute().get('labels', [])

    for label in labels:
        if label['name'] == label_name:
            return label['id']

    new_label = service.users().labels().create(
        userId='me',
        body={'name': label_name, 'labelListVisibility': 'labelShow', 'messageListVisibility': 'show'}
    ).execute()

    return new_label['id']


def apply_label(service, message_id, label_id):
    service.users().messages().modify(
        userId='me',
        id=message_id,
        body={'addLabelIds': [label_id]}
    ).execute()


if __name__ == '__main__':
    service = get_gmail_service()

    interview_label_id = get_or_create_label(service, 'Agent/Interview')
    job_related_label_id = get_or_create_label(service, 'Agent/Job-Related')

    messages = list_recent_messages(
        service,
        max_results=100,
        query='subject:(interview OR application OR recruiter OR position OR offer) newer_than:7d'
    )

    for msg in messages:
        details = get_message_details(service, msg['id'])
        result = classify_email(details['sender'], details['subject'])

        print(f"From: {details['sender']}")
        print(f"Subject: {details['subject']}")
        print(f"→ Category: {result['category']} (confidence: {result['confidence']})")

        if result['category'] == 'interview' and result['confidence'] >= 0.6:
            apply_label(service, msg['id'], interview_label_id)
            print("  ✓ Labeled as Agent/Interview")
        elif result['category'] == 'job_related' and result['confidence'] >= 0.6:
            apply_label(service, msg['id'], job_related_label_id)
            print("  ✓ Labeled as Agent/Job-Related")

        print("-" * 40)
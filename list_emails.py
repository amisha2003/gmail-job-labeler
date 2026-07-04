from auth_test import get_gmail_service

def list_recent_messages(service, max_results=10, query=None):
    request_params = {
        'userId': 'me',
        'maxResults': max_results,
        'labelIds': ['INBOX']
    }

    if query:
        request_params['q'] = query
        del request_params['labelIds']

    results = service.users().messages().list(**request_params).execute()

    messages = results.get('messages', [])
    return messages

def get_message_details(service, message_id):
    message =service.users().messages().get(
        userId='me',
        id=message_id,
        format='full',
        metadataHeaders=['FROM','Subject']
    ).execute()

    headers=message['payload']['headers']
    subject = next((h['value'] for h in headers if h['name'] == 'Subject'), '(no subject)')
    sender = next((h['value'] for h in headers if h['name'] == 'From'), '(unknown sender)')

    return {'id': message_id, 'subject': subject, 'sender': sender}



if __name__ == '__main__':
    service = get_gmail_service()
    messages = list_recent_messages(service)

    print(f"Found {len(messages)} recent messages:\n")

    for msg in messages:
        details = get_message_details(service, msg['id'])
        print(f"From: {details['sender']}")
        print(f"Subject: {details['subject']}")
        print("-" * 40)
import time
import requests
from bs4 import BeautifulSoup
import smtplib
from email.mime.text import MIMEText

# Configuration
EMAIL_HOST = 'smtp.example.com'
EMAIL_PORT = 587
EMAIL_USERNAME = 'your-email@example.com'
EMAIL_PASSWORD = 'your-email-password'
TARGET_URL = 'https://www.apple.com/de/shop/refurbished/mac/mac-studio'  # Replace with the target URL
#KEYWORD = "Refurbished Mac mini"
#KEYWORD = "mini"
#KEYWORD = "Refurbished Mac studio"
KEYWORD = "studio"

def fetch_page(url):
    print(f"Fetching {url}...")
    response = requests.get(url, timeout=10)
    print(f"Received response with status code: {response.status_code}")
    if response.status_code == 200:
        return response.text
    else:
        print(f"Failed to fetch {url}")
        return None

def parse_content(content, keyword):
    print("Parsing content...")
    soup = BeautifulSoup(content, 'html.parser')
    text = soup.get_text()
    #print(f"Extracted text: {text[:200000]}...")  # Print first 200 characters for debugging
    if keyword in text:
        return True
    else:
        print(f"Keyword '{keyword}' not found in the content.")
        return False

def send_email(body):
    msg = MIMEText(body)
    msg['Subject'] = 'Refurbished Mac Studio Found'
    msg['From'] = EMAIL_USERNAME
    msg['To'] = EMAIL_USERNAME  # Change to your email if desired
    with smtplib.SMTP(EMAIL_HOST, EMAIL_PORT) as smtp:
        smtp.starttls()
        smtp.login(EMAIL_USERNAME, EMAIL_PASSWORD)
        smtp.send_message(msg)

def send_notification(body):
    url = "https://ntfy.sh/g_mac_bot"
    headers = {'Content-Type': 'text/plain'}
    response = requests.post(url, data=body, headers=headers)
    if response.status_code == 200:
        print("Notification sent successfully")
    else:
        print(f"Failed to send notification: {response.status_code}")

def main():
    print("Bot is starting...")
    try:
        while True:
            try:
                content = fetch_page(TARGET_URL)
                if content and parse_content(content, KEYWORD):
                    print(f"Keyword '{KEYWORD}' found on the website.")
                    #send_email(f"Keyword '{KEYWORD}' found on the website.\n\n{TARGET_URL}")
                    send_notification(f"HEY!!!!!! GO GO GO!!!! Keyword '{KEYWORD}' found on the website!!!\n\n{TARGET_URL}")
                else:
                    send_notification(f"Keyword '{KEYWORD}' NOT found on the website.\n\n{TARGET_URL}")
            except requests.exceptions.Timeout:
                print(f"Request timed out for {TARGET_URL}")
                send_notification(f"Timeout for {TARGET_URL}")
            except Exception as e:
                print(f"Error occurred: {e}")
                send_notification(f"Error occurred: {e}")
            time.sleep(1800)  # Adjust sleep time to 30 minutes
    except KeyboardInterrupt:
        print("Bot stopped.")
if __name__ == "__main__":
    main()
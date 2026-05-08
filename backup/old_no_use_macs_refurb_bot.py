import requests
from bs4 import BeautifulSoup
import smtplib

def get_mac_studio_inventory(url):
    response = requests.get(url)
    soup = BeautifulSoup(response.text, 'html.parser')
    print ("======= SOUP CONTENT =======")
    print (soup.prettify())  # Debug: Print the HTML content to understand its structure
    print ("======= End of SOUP =======")

    devices = []
    for item in soup.find_all('div', class_='rf-refurb-category-grid-no-js'):
        if item.find('Refurbished Mac mini Apple M2 Pro Chip'):
            print ('Found Refurbished Mac mini Apple M2 Pro Chip')
     

        name = item.find('h3').text.strip()
        print ("======= NAME CONTENT =======")
        print (name)
        print ("======= End of NAME =======")
        # ram = item.find('span', class_='ram-size').text.strip()
        
        # if ram in ['64GB', '96GB', '128GB']:
        #     devices.append({'name': name, 'ram': ram})
    
    print ("======= devices CONTENT =======")
    print (devices)
    print ("======= End of devices =======")
    
    return devices

#def send_email(device_details):
    # with open('/Volumes/SamsungT7/gen/Library/Mobile\ Documents/com~apple~CloudDocs/Works/Dev/AI/CodeBountyFactory/MacRefurbBot/credentials.txt') as f:
    #     content = f.read()
    
    # sender_email = content.split('\n')[0]
    # password = content.split('\n')[1]
    
    # receiver_email = "ligenhome@gmail.com"
    
    # with smtplib.SMTP('smtp.sendgrid.net', 587) as server:
    #     server.starttls()
    #     server.login(sender_email, password)
    #     server.sendmail(sender_email, receiver_email, device_details)

def main():
    url = "https://www.apple.com/de/shop/refurbished/mac/mac-mini"  # Replace with the actual URL to check availability
    available_devices = get_mac_studio_inventory(url)
    
    if available_devices:
        device_details = "\n".join([f'{device["name"]} - RAM: {device["ram"]}' for item in available_devices])
        print (f"Available Mac Studio devices with 64GB RAM:\n{device_details}") # TODO: better message
        #send_email(device_details)

if __name__ == "__main__":
    main()
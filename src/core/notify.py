import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def notify_to_smartphone(message):
    requests.post("https://ntfy.sh/T_invest_notifications",
    data=message.encode(encoding='utf-8'), verify=False)


# import requests

# requests.post(
#     "https://ntfy.sh",
#     data="Backup finished with warnings.",
#     headers={
#         "Title": "Server Backup",
#         "Priority": "high",          # Options: max/urgent (5), high (4), default (3), low (2), min (1)
#         "Tags": "warning,backup,cd"  # Comma-separated list of tags/emojis
#     }
# )
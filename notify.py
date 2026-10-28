import requests


def notify_to_smartphone(message):
    requests.post("https://ntfy.sh/T_invest_notifications",
    data=message.encode(encoding='utf-8'), verify=False)
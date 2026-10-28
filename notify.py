import requests


requests.post("https://ntfy.sh/T_invest_notifications",
    data="Backup successful 😀".encode(encoding='utf-8'), verify=False)
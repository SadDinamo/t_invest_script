py --version
py -m venv venv
CALL .\venv\Scripts\activate
py -m pip install t-tech-investments --index-url https://opensource.tbank.ru/api/v4/projects/238/packages/pypi/simple --trusted-host opensource.tbank.ru
py -m pip install -r requirements.txt
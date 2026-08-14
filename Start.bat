@echo off
@echo Trying to update
git pull
@echo Starting
CALL .\venv\Scripts\activate
python main.py
pause
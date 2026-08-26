@echo off
@echo Trying to update
git reset --hard
git pull
@echo Starting
@echo(
CALL .\venv\Scripts\activate
python main.py
pause
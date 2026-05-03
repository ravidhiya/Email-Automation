@echo off
echo Installing requirements...
pip install -r requirements.txt

echo Installing Playwright browsers (Required for the Agent UI)...
playwright install chromium

echo Building Client Executable Application...
pyinstaller --onefile --name "AnniversaryAgent" anniversary_agent.py

echo.
echo ==============================================================
echo Build Complete!
echo You can now find the standalone application in the \dist\ folder.
echo Copy the AnniversaryAgent.exe file and give it to your client.
echo ==============================================================
pause

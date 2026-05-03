# Autonomous HR Anniversary Agent

This is a standalone, scheduled application that logs into your Gmail, checks for HR anniversary emails received today, automatically drafts a unique greeting using your local Ollama instance, replies to the email, and logs the action out to `anniversary_log.md`.

## Prerequisites (For the Developer)
1. **Python 3.8+** installed on the build machine.

## How to Package for the Client
1. Double click `build_exe.bat`. This will:
   - Install all required Python packages.
   - Install the Chromium browser engine used by the agent.
   - Compile the script into a standalone executable.
2. Provide the generated `dist/AnniversaryAgent.exe` file to your client.

## Client Instructions (For your Client)
*Note: Ensure the client has Ollama installed locally and running with the `llama3` model before use.*

1. Run the `AnniversaryAgent.exe` application. Keep the console window open to allow it to run continuously in the background.
2. **First Run**: The agent will open a browser window and pause for 60 seconds. **You must manually log in to your Google Account** during this time.
3. The session is saved locally! Future runs will automatically skip the login phase and proceed directly to checking emails.
4. The agent will run its automation immediately on startup, and will then schedule itself automatically to run every day at **09:00 AM**.
5. Log tracking will automatically generate in the same folder as `anniversary_log.md`.

## Direct UI Interaction Note
Because an Antigravity browser extension cannot be safely exported as a standalone application for clients, this application uses **Playwright**. Which perfectly replicates the exact mechanics of a Chrome Extension — it interacts directly with the DOM and dynamically rendered Gmail UI inside a genuine Chromium browser context, just safely packaged as an autonomous application!

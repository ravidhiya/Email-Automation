import os
import time
import datetime
import requests
import schedule
from playwright.sync_api import sync_playwright

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "llama3" # You can change this to 'mistral' or whichever model the client has

def get_ollama_greeting(name):
    print(f"[*] Drafting greeting for {name} using local Ollama ({OLLAMA_MODEL})...")
    prompt = f"Write a single, very short, friendly, and professional work anniversary greeting for an employee named {name}. Do not use quotes, do not say 'Here is the greeting', just output the greeting text."
    
    try:
        response = requests.post(OLLAMA_URL, json={
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False
        }, timeout=30)
        
        if response.status_code == 200:
            greeting = response.json().get("response", "").strip()
            # Clean up potential quotes
            greeting = greeting.strip('"').strip("'")
            print(f"    -> Generated: {greeting}")
            return greeting
        else:
            print(f"[!] Error from Ollama: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"[!] Failed to connect to local Ollama at {OLLAMA_URL}: {e}")
        print("    -> Ensure Ollama is running and the model is installed.")
    
    # Fallback greeting if Ollama fails
    fallback = f"Happy Work Anniversary, {name}! Thank you for all your hard work."
    print(f"    -> Using fallback: {fallback}")
    return fallback

def run_task():
    print(f"\n=======================================================")
    print(f"[*] Running Scheduled Anniversary Agent: {datetime.datetime.now()}")
    
    user_data_dir = os.path.join(os.getcwd(), 'gmail_session_data')
    messaged_names = []

    with sync_playwright() as p:
        # Launch persistent context. Client logs in once, and session is saved.
        context = p.chromium.launch_persistent_context(
            user_data_dir=user_data_dir,
            headless=False, # UI directly visible as requested
            args=['--disable-blink-features=AutomationControlled']
        )
        page = context.pages[0] if context.pages else context.new_page()

        try:
            print("[*] Navigating to Gmail...")
            page.goto('https://mail.google.com/')
            page.wait_for_load_state('networkidle')
            time.sleep(3)

            # Check if login is required
            if "ServiceLogin" in page.url or "signin" in page.url:
                print("\n[!] IMPORTANT: First time setup required!")
                print("Please log into your Gmail account in the browser window.")
                print("Waiting up to 60 seconds for login completion...")
                try:
                    page.wait_for_url("**/#inbox*", timeout=60000)
                    print("[*] Login detected successfully.")
                except Exception:
                    print("[!] Login timed out or still pending. Will proceed but it might fail if not logged in.")
            
            # Formulate the search URL
            query = 'from:HR "Work Anniversary" newer_than:1d'
            print(f"[*] Searching Gmail for: {query}")
            search_url = f"https://mail.google.com/mail/u/0/#search/{query.replace(' ', '+').replace(':', '%3A').replace('\"', '%22')}"
            
            page.goto(search_url)
            page.wait_for_load_state('networkidle')
            time.sleep(4)

            email_rows = page.locator('tr.zA')
            count = email_rows.count()
            print(f"[*] Found {count} matching email thread(s) in search results.")

            for i in range(count):
                print(f"\n[*] Processing email {i+1} of {count}...")
                
                # Re-locate because the DOM changes when we navigate back and forth
                email_rows = page.locator('tr.zA')
                if i >= email_rows.count():
                    break
                    
                row = email_rows.nth(i)
                row.click()
                time.sleep(3)
                
                body_locator = page.locator('div.a3s').first
                if not body_locator.is_visible():
                    print("[!] Could not find email body.")
                    page.go_back()
                    time.sleep(3)
                    continue
                    
                email_text = body_locator.inner_text()
                
                extract_prompt = f"Extract the employee's name who is celebrating an anniversary from the following HR email. Return ONLY the name, nothing else. Email: {email_text[:1000]}"
                
                name = "Employee"
                try:
                    print("[*] Extracting name via Ollama...")
                    ext_res = requests.post(OLLAMA_URL, json={"model": OLLAMA_MODEL, "prompt": extract_prompt, "stream": False})
                    if ext_res.status_code == 200:
                        extracted = ext_res.json().get("response", "").strip()
                        extracted = extracted.strip('"').strip("'")
                        if len(extracted) < 30: # sanity check
                            name = extracted
                except Exception:
                    print("[!] Failed to extract name via Ollama.")
                
                print(f"[*] Extracted Name: {name}")
                
                greeting = get_ollama_greeting(name)
                
                # Click Reply
                print("[*] Clicking Reply...")
                reply_btn = page.locator('div[aria-label="Reply"]').first
                if not reply_btn.is_visible():
                    reply_btn = page.locator('span[role="link"]:has-text("Reply")').first
                
                if reply_btn.is_visible():
                    reply_btn.click()
                    time.sleep(2)
                else:
                    print("[!] Reply button not found. Skipping.")
                    page.go_back()
                    time.sleep(3)
                    continue

                # Type Greeting
                print("[*] Typing greeting...")
                textbox = page.locator('div[role="textbox"][aria-label="Message Body"]').first
                if textbox.is_visible():
                    textbox.click()
                    textbox.fill(greeting)
                    time.sleep(1)
                else:
                    print("[!] Message textbox not found. Skipping.")
                    page.go_back()
                    time.sleep(3)
                    continue

                # Click Send
                print("[*] Clicking Send...")
                send_btn = page.locator('div[role="button"][aria-label^="Send"]').first
                if not send_btn.is_visible():
                    send_btn = page.locator('div[role="button"]:has-text("Send")').first

                if send_btn.is_visible():
                    send_btn.click()
                    messaged_names.append(name)
                    print(f"[*] Message SENT to {name}.")
                    time.sleep(4) # Wait for send to complete
                else:
                    print("[!] Send button not found. Skipping.")
                
                page.go_back()
                time.sleep(3)
                
        except Exception as e:
            print(f"[!] An error occurred during the automation run: {e}")
        finally:
            print("[*] Closing browser for this run.")
            context.close()

    if messaged_names:
        log_file = "anniversary_log.md"
        print(f"[*] Logging {len(messaged_names)} sent messages to {log_file}")
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(f"\n## Run Date: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"- Sent greetings to: {', '.join(messaged_names)}\n")

def main():
    print("=======================================================")
    print("      Autonomous HR Anniversary Extension Agent        ")
    print("=======================================================")
    print("This agent will check Gmail every morning at 09:00 AM, ")
    print("use local Ollama to draft greetings, and reply to HR.  ")
    print("Ensure Ollama is running on http://localhost:11434     ")
    print("=======================================================")
    
    print("\n[*] Performing initial run upon launch...")
    run_task()
    
    print("\n[*] Agent is now in idle mode, waiting for next scheduled run (09:00 AM daily)...")
    schedule.every().day.at("09:00").do(run_task)
    
    while True:
        try:
            schedule.run_pending()
            time.sleep(60)
        except KeyboardInterrupt:
            print("\n[*] Agent shutting down.")
            break

if __name__ == "__main__":
    main()

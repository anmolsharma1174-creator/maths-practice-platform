import anthropic

import os

from typing import Final
from llm import get_reply
from history import save_history, load_history



HISTORY_FILE = "history.json"
SYSTEM_PROMPT: Final = "You are a friendly maths tutor for NSW high-school students. Explain step by step, use Australian spelling, and keep answers under 150 words."


def main():
    if "ANTHROPIC_API_KEY" not in os.environ:
        print('No API key found. Run: export ANTHROPIC_API_KEY="your-key"')
        return
        
    messages = load_history(HISTORY_FILE)
    
    if messages:
        print(f"Loaded {len(messages)} earlier messages")
    
    try:
        while True:
            text = input("You: ").strip()
            if not text:
                continue
            elif text.startswith("/"):
                if not handle_command(text, messages, HISTORY_FILE):
                    break
                continue
            else:
                new_user = {'role' : 'user', 'content' : text}
                messages.append(new_user)
                
                try:
                    reply = get_reply(messages, SYSTEM_PROMPT)
                except anthropic.AuthenticationError:
                    print("Your API key was rejected. Check it in the console.")
                    messages.pop()
                    break
                except anthropic.APIConnectionError:
                    print("Can't reach the AI. Check your connection and try again.")
                    messages.pop()
                    continue
                except anthropic.RateLimitError:
                    print("Too many requests. Wait a minute and try again.")
                    messages.pop()
                    continue
                except anthropic.APIStatusError as e:
                    print(f"The AI service had a problem (error {e.status_code}).")
                    messages.pop()
                    continue
                
                new_response = {'role' : 'assistant', 'content' : reply}
                messages.append(new_response)
                print("Bot: " + reply)
                save_history(messages, HISTORY_FILE)
    except KeyboardInterrupt:
        save_history(messages, HISTORY_FILE)
        print("\nGoodbye")

            
def handle_command(text, messages, path):
    if text == "/save":
        save_history(messages, path)
        print("Saved")
        return True
    elif text == "/clear":
        messages.clear()
        save_history(messages, path)
        print("Started a new conversation")
        return True
    elif text == "/history":
        print(f"{len(messages)} messages in memory")
        return True
    elif text == "/quit":
        save_history(messages, path)
        print("Goodbye")
        return False
    else:
        print("Unknown command")
        print("Here are the four commands: \n1./Save \n2.Clear \n3.History \n4.Quit")
        return True
        


if __name__ == "__main__":
    main()
        
        
    
    
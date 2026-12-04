import json

def save_history(messages, path):
    with open(path, "w") as f:
        json.dump(messages, f, indent=2)

def load_history(path):
   try:
       with open(path) as f:
           return json.load(f)
   except FileNotFoundError:
       return []
   except json.JSONDecodeError:
       print("History file was damaged, starting fresh.")
       return []
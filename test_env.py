from dotenv import load_dotenv
import os

load_dotenv()

print("BOT_TOKEN value:", os.getenv("BOT_TOKEN"))
print("CHAT_ID value:", os.getenv("CHAT_ID"))

if os.getenv("BOT_TOKEN") is None:
    print("BOT_TOKEN is None → problem still exists")
else:
    print("BOT_TOKEN looks good")

if os.getenv("CHAT_ID") is None:
    print("CHAT_ID is None → problem still exists")
else:
    print("CHAT_ID looks good")
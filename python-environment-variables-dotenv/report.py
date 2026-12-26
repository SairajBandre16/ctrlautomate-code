import os

from dotenv import load_dotenv

load_dotenv()  # reads .env and fills os.environ

token = os.environ["TELEGRAM_BOT_TOKEN"]
print(os.environ["DB_URL"])  # postgres://user@localhost:5432/app

from google import genai
import os
from dotenv import load_dotenv

# Load the .env file
load_dotenv()

# Access the variables
api_key = os.getenv("GEMINI_API_KEY")
print(api_key)

# Automatically detects GEMINI_API_KEY from environment variables
client = genai.Client()
# select the required model
response = client.models.generate_content(
    model="gemini-3.6-flash",
    contents="Explain how quantum computing works in two simple sentences."
)

print(response.text)
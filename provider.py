import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    base_url="https://openrouter.ai/api/v1", api_key=os.environ["OPENROUTER_API_KEY"]
)

def llm_response(prompt)->str:
    response = client.chat.completions.create(
        model="recursive/flint-v1.1:free",
        messages=[
            {"role": "user", "content": prompt},
        ],
    )

    return response.choices[0].message.content



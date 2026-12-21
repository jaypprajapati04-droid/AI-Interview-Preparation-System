import requests

url = "http://127.0.0.1:8080/v1/chat/completions"

data = {
    "model": "Qwen3-4B",
    "messages": [
        {
            "role": "system",
            "content": "You are a helpful AI interview assistant."
        },
        {
            "role": "user",
            "content": "Hello! Introduce yourself as an AI interview assistant."
        }
    ],
    "temperature": 0.7,
    "max_tokens": 200,
    "stream": False
}

response = requests.post(
    url,
    json=data,
    timeout=120
)

print("Status:", response.status_code)
print()
print(response.json()["choices"][0]["message"]["content"])
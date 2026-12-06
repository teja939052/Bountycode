import os
import httpx
import asyncio
import json

api_key = os.getenv('OPENROUTER_API_KEY')
print('API key loaded:', bool(api_key))
if api_key:
    print(f'API key starts with: {api_key[:20]}...')

async def test():
    url = 'https://openrouter.ai/api/v1/chat/completions'
    headers = {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json',
        'HTTP-Referer': 'https://bountycode.app',
        'X-Title': 'BountyCode',
    }
    data = {
        'model': 'nvidia/nemotron-3.5-lightning:free',
        'messages': [{'role': 'user', 'content': 'Say hello in 5 words'}],
        'max_tokens': 20,
    }
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(url, headers=headers, json=data)
            print(f'Status: {resp.status_code}')
            print(f'Headers: {dict(resp.headers)}')
            if resp.status_code == 200:
                result = resp.json()
                print(f'Full response: {json.dumps(result, indent=2)}')
                choices = result.get("choices", [])
                if choices:
                    first_choice = choices[0]
                    message = first_choice.get("message", {})
                    content = message.get("content")
                    print(f'Content: "{content}"')
                    print(f'Finish reason: {first_choice.get("finish_reason")}')
                    print(f'Stop reason: {first_choice.get("stop_reason")}')
            else:
                print(f'Error: {resp.text}')
    except Exception as e:
        print(f'Error: {e}')

asyncio.run(test())

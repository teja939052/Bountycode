import os
import httpx
import asyncio

api_key = os.getenv('GROQ_API_KEY')
print('API key loaded:', bool(api_key))

async def test():
    url = 'https://api.groq.com/openai/v1/chat/completions'
    headers = {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json',
    }
    
    # Test available models
    models_to_try = [
        'qwen/qwen3.8-27b',
        'openai/gpt-oss-20b',
        'allam-2-7b',
    ]
    
    for model in models_to_try:
        print(f'\n--- Testing model: {model} ---')
        data = {
            'model': model,
            'messages': [{'role': 'user', 'content': 'Say hello in 5 words'}],
            'max_tokens': 20,
        }
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.post(url, headers=headers, json=data)
                print(f'Status: {resp.status_code}')
                if resp.status_code == 200:
                    result = resp.json()
                    print(f'Response: {result["choices"][0]["message"]["content"]}')
                    print('SUCCESS!')
                    break
                else:
                    print(f'Error: {resp.text[:200]}')
        except Exception as e:
            print(f'Error: {e}')

asyncio.run(test())

import os, httpx, asyncio

async def test():
    api_key = os.getenv('OPENROUTER_API_KEY')
    has_key = bool(api_key)
    prefix = api_key[:20] if api_key else "MISSING"
    print(f'API key loaded: {has_key} (starts with: {prefix}...)')
    if not api_key:
        print('No API key found!')
        return

    url = 'https://openrouter.ai/api/v1/chat/completions'
    headers = {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json',
        'HTTP-Referer': 'https://bountycode.app',
        'X-Title': 'BountyCode',
    }
    data = {
        'model': 'google/gemini-2.0-flash-001',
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
            else:
                print(f'Error: {resp.text}')
    except Exception as e:
        print(f'Error: {e}')

asyncio.run(test())

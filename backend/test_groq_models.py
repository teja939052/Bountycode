import os
import httpx
import asyncio

api_key = os.getenv('GROQ_API_KEY')

async def test():
    url = 'https://api.groq.com/openai/v1/models'
    headers = {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json',
    }
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(url, headers=headers)
            print(f'Status: {resp.status_code}')
            if resp.status_code == 200:
                result = resp.json()
                models = result.get('data', [])
                print(f'Available models ({len(models)}):')
                for m in models[:20]:  # Show first 20
                    print(f'  - {m.get("id", "unknown")}')
                if len(models) > 20:
                    print(f'  ... and {len(models) - 20} more')
            else:
                print(f'Error: {resp.text}')
    except Exception as e:
        print(f'Error: {e}')

asyncio.run(test())

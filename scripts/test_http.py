import httpx
import asyncio
import os

async def main():
    # 取消设置代理
    for key in ["http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "all_proxy", "NO_PROXY", "no_proxy"]:
        if key in os.environ:
            del os.environ[key]

    url = "https://api.deepseek.com/v1"
    print(f"Testing connection to {url}")
    try:
        async with httpx.AsyncClient(trust_env=False) as client:
            resp = await client.get(url)
            print(f"Status: {resp.status_code}")
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())

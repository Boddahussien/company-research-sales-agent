import asyncio
from dotenv import load_dotenv

from infrastructure.aurai_llm import AuraiLLMAdapter


load_dotenv()


async def main():

    print("========== AURAI ADAPTER TEST ==========")

    adapter = AuraiLLMAdapter()

    result = await adapter.generate_report(
        company_name="Microsoft",
        company_domain="microsoft.com",
        content="Microsoft is a technology company that provides cloud, AI, software and productivity products.",
    )

    print("\n========== RESULT ==========")
    print(result)

    print("\n========== TEST FINISHED ==========")


asyncio.run(main())
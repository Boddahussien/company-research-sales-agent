import asyncio

from infrastructure.aurai_llm import AuraiLLMAdapter


async def main():
    print("========== AURAI SIMPLE JSON TEST ==========")

    adapter = AuraiLLMAdapter()

    response = await adapter.llm.ainvoke(
        'Return ONLY valid JSON with this structure: '
        '{"action": "search", "query": "Microsoft latest news"}'
    )

    print("\n========== RESPONSE ==========")
    print(response)

    print("\n========== CONTENT ==========")
    print(response.content)


if __name__ == "__main__":
    asyncio.run(main())
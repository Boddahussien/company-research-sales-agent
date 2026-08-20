import asyncio

from infrastructure.aurai_llm import AuraiLLMAdapter


async def main():
    print("========== AURAI TOOL CALLING TEST ==========")

    adapter = AuraiLLMAdapter()

    response = await adapter.decide_next_action(
        company_name="Microsoft",
        company_domain="microsoft.com",
        research_context="No research available yet.",
    )

    print("\n========== RESPONSE ==========")
    print(response)

    print("\n========== TOOL CALLS ==========")
    print(getattr(response, "tool_calls", None))

    print("\n========== RESPONSE TYPE ==========")
    print(type(response))


if __name__ == "__main__":
    asyncio.run(main())
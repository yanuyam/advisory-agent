import os

from dotenv import load_dotenv
from pydantic import validate_call
from pydantic_ai import Agent
from tavily import AsyncTavilyClient

from schemas import FinancialSummary, GSTSummary, TDSSummary, WebSearchResult

load_dotenv()


gst_agent = Agent(model="openai/gpt-oss-safeguard-20b", output_type=GSTSummary)


@validate_call
@agent.tool_plain
async def search_web(query: str) -> WebSearchResult:
    """
    Search the web to verify latest Indian financial rules relating GST, TDS and other financial regulations.
    Search results are required to from official verified sources only. Do you not assume any numbers or facts from search results.
    Check for the date of the search results to ensure they are from a recent official source.
    Use this when client situation requires updated financial information or fact checking.
    """
    days_back = "month"
    client = AsyncTavilyClient(api_key=os.getenv("TAVILY_API_KEY"))
    results = await client.search(
        query,
        max_results=3,
        time_range=days_back,
        include_domains=[
            "gst.gov.in",
            "cbic-gst.gov.in",
            "incometaxindia.gov.in",
            "incometax.gov.in",
            "tdscpc.gov.in",
            "indiabudget.gov.in",
            "cleartax.in",
        ],
    )
    return results

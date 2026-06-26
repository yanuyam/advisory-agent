import os

from dotenv import load_dotenv
from tavily import TavilyClient

load_dotenv()


def search_web(query: str) -> dict:
    """
    Search the web to verify latest Indian financial rules relating GST, TDS and other financial regulations.
    Search results are required to from official verified sources only. Do you not assume any numbers or facts from search results.
    Check for the date of the search results to ensure they are from a recent official source.
    Use this when client situation requires updated financial information or fact checking.
    """

    client = TavilyClient(api_key=os.environ.get("TAVILY_API_KEY"))
    results = client.search(
        query,
        max_results=1,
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


r = search_web(
    "latest Indian financial rules relating GST, TDS and other financial regulations"
)
print(r.get("results"))
print(r.get("results", "No result found")[0].get("content"))

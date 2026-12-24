import os
import re
import json
import time
import requests
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(
    api_key=os.environ["GROQ_API_KEY"],
    base_url="https://api.groq.com/openai/v1",
)
MODEL = "openai/gpt-oss-120b"
HEADERS = {"User-Agent": "research-agent-student-project"}
WIKI_API = "https://en.wikipedia.org/w/api.php"
PAGE_CHARS = 3000  # smaller pages = fewer tokens per request


def search(query):
    r = requests.get(
        WIKI_API,
        params={
            "action": "query",
            "list": "search",
            "srsearch": query,
            "format": "json",
            "srlimit": 5,
        },
        headers=HEADERS,
        timeout=15,
    )
    r.raise_for_status()
    results = r.json()["query"]["search"]
    if not results:
        return "No results found."
    out = []
    for x in results:
        title = x["title"]
        url = "https://en.wikipedia.org/wiki/" + title.replace(" ", "_")
        snippet = re.sub(r"<.*?>", "", x["snippet"])
        out.append(f"{title}\n{url}\n{snippet}")
    return "\n\n".join(out)


def read_page(title):
    r = requests.get(
        WIKI_API,
        params={
            "action": "query",
            "prop": "extracts",
            "explaintext": 1,
            "titles": title,
            "redirects": 1,
            "format": "json",
        },
        headers=HEADERS,
        timeout=15,
    )
    r.raise_for_status()
    pages = r.json()["query"]["pages"]
    page = next(iter(pages.values()))
    text = page.get("extract")
    if not text:
        return f"No page found with the title '{title}'."
    url = "https://en.wikipedia.org/wiki/" + page["title"].replace(" ", "_")
    return f"Source: {url}\n\n{text[:PAGE_CHARS]}"


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search",
            "description": "Search Wikipedia. Returns titles, URLs and short snippets.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The search query"}
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_page",
            "description": "Read the text of one Wikipedia article by its exact title.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Exact article title"}
                },
                "required": ["title"],
            },
        },
    },
]

SYSTEM = (
    "You are a research assistant. You have exactly two tools: `search` "
    "(finds Wikipedia articles, returns short snippets) and `read_page` "
    "(reads the text of one article by exact title). Do not call any other "
    "tool. Search first, then use read_page on the most relevant article "
    "to get details. Base your answer only on what you read. Keep the answer "
    "short. Cite sources only as plain URLs at the end, with no other "
    "citation markers. If you cannot find the answer, say so instead of "
    "guessing. "
    "Check the question's premise before answering: if it assumes something "
    "your sources do not support or contradict (for example an event that "
    "did not happen), say the premise is wrong instead of answering as if it "
    "were true. "
    "For questions about the latest, current or newest version or status of "
    "something, give what your source says and add that your source may be "
    "out of date and should be checked on the official website."
)


def run_tool(name, args):
    try:
        if name == "search":
            return search(**args)
        if name == "read_page":
            return read_page(**args)
        return f"Unknown tool '{name}'. Available tools: search, read_page."
    except Exception as e:
        return f"Tool error: {e}"


def call_llm(messages, tools=None, retries=4):
    """Call the model, retrying after rate-limit or tool-name errors."""
    kwargs = {"tools": tools} if tools else {}
    for attempt in range(retries):
        try:
            return client.chat.completions.create(
                model=MODEL, messages=messages, **kwargs
            )
        except Exception as e:
            if attempt == retries - 1:
                raise
            wait = 10 * (attempt + 1)
            print(f"   (API error, retrying in {wait}s: {str(e)[:80]})")
            time.sleep(wait)


def run_agent(question, max_steps=8):
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": question},
    ]

    for step in range(max_steps):
        last = step == max_steps - 1
        if last:
            messages.append(
                {
                    "role": "user",
                    "content": "Step limit reached. Give your best final answer "
                    "now, using only what you found. If you did not find it, "
                    "say so.",
                }
            )

        try:
            response = call_llm(messages, tools=None if last else TOOLS)
        except Exception as e:
            return f"API error: {e}"

        msg = response.choices[0].message
        messages.append(msg)

        if not msg.tool_calls:
            return msg.content

        for call in msg.tool_calls:
            args = json.loads(call.function.arguments)
            print(f"[step {step + 1}] {call.function.name}: {args}")
            output = run_tool(call.function.name, args)
            messages.append(
                {"role": "tool", "tool_call_id": call.id, "content": output}
            )

    return "Stopped without a final answer."


if __name__ == "__main__":
    q = "Who proposed the transformer architecture, and in which year?"
    print(run_agent(q))
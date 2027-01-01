"""Two agents that research a topic in turn: one finds facts, the other writes the report."""

from __future__ import annotations

import os

from crewai import LLM, Agent, Crew, Process, Task
from crewai.tools import tool
from ddgs import DDGS

MODEL = os.getenv("OLLAMA_MODEL", "llama3")
OLLAMA_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

REPORT_RULES = """Write a Markdown report with exactly these sections:
1. ## Summary
2. ## Key figures (a table with the columns Figure, Value and Source)
3. ## Analysis (three paragraphs)
4. ## Chart (a Mermaid pie chart, see below)
5. ## Recommendations
6. ## References (the links you used, as a list)

Use only facts from the findings. If a figure is missing, say so. Never invent a number or a link.

The chart must follow this pattern, with plain numbers and no % or currency signs:
```mermaid
pie title Short title
    "First label" : 60
    "Second label" : 40
```
"""


@tool("Web search")
def web_search(query: str) -> str:
    """Search the web. Returns the title, text and link of each result."""
    try:
        results = DDGS().text(query, max_results=6)
    except Exception as error:  # the search service limits how often it can be used
        return f"The search failed: {error}"
    return "\n\n".join(f"{r['title']}\n{r['body']}\n{r['href']}" for r in results) or "No results."


def language_model() -> LLM:
    llm = LLM(model=f"ollama/{MODEL}", base_url=OLLAMA_URL, temperature=0.2)
    # Llama 3 has no built-in tool calls. This makes CrewAI ask for them in plain text,
    # which every model can do.
    object.__setattr__(llm, "supports_function_calling", lambda: False)
    return llm


def research(topic: str) -> str:
    """Run both agents and return the report as Markdown."""
    llm = language_model()
    scout = Agent(
        role="Logistics data scout",
        goal="Find exact figures and recent trends, each with its link",
        backstory="You collect data and dislike vague statements.",
        tools=[web_search],
        llm=llm,
        max_iter=6,
    )
    analyst = Agent(
        role="Logistics analyst",
        goal="Turn findings into a clear report",
        backstory="You write for busy managers and never state a figure without its source.",
        llm=llm,
    )
    find = Task(
        description="Search the web about this topic and collect figures and links: {topic}",
        expected_output="A list of facts, each with its number and link.",
        agent=scout,
    )
    write = Task(
        description="Write a report about: {topic}\n\n{rules}",
        expected_output="A Markdown report.",
        agent=analyst,
        context=[find],
    )
    crew = Crew(agents=[scout, analyst], tasks=[find, write], process=Process.sequential)
    return str(crew.kickoff(inputs={"topic": topic, "rules": REPORT_RULES}))


def answer(report: str, question: str) -> str:
    """Answer a follow-up question from a finished report."""
    return language_model().call([
        {"role": "system", "content": "Answer using only this report. If it does not say, tell the user.\n\n" + report},
        {"role": "user", "content": question},
    ])

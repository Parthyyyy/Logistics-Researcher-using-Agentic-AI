import crew


def test_tools_are_requested_in_plain_text():
    assert crew.language_model().supports_function_calling() is False


def test_search_result_has_title_text_and_link(monkeypatch):
    class Search:
        def text(self, query, max_results):
            return [{"title": "T", "body": "B", "href": "https://example.com"}]

    monkeypatch.setattr(crew, "DDGS", Search)
    assert crew.web_search.run("rates") == "T\nB\nhttps://example.com"


def test_search_failure_is_reported_to_the_agent(monkeypatch):
    class Broken:
        def text(self, *args, **kwargs):
            raise TimeoutError("slow")

    monkeypatch.setattr(crew, "DDGS", Broken)
    assert crew.web_search.run("rates") == "The search failed: slow"

from book_studio.studio.ai import AiChoice, parse_choice


def test_keeps_a_supported_choice():
    assert parse_choice({"provider": "codex", "model": "gpt-5.5"}) == AiChoice("codex", "gpt-5.5")


def test_removed_provider_becomes_automatic():
    assert parse_choice({"provider": "gemini", "model": "imagen-3.0-generate-002"}) == AiChoice()

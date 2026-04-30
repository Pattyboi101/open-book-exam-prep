from unittest.mock import MagicMock, patch
from pipeline.claude_client import ClaudeClient, CachedBlock

def test_complete_passes_cache_control_to_sdk():
    fake_anthropic = MagicMock()
    fake_response = MagicMock()
    fake_response.content = [MagicMock(text="hello")]
    fake_anthropic.messages.create.return_value = fake_response

    c = ClaudeClient(client=fake_anthropic, model="claude-opus-4-7")
    out = c.complete(
        system="sys prompt",
        cached_blocks=[CachedBlock(label="corpus", content="big corpus body")],
        user_message="now process L05",
    )
    assert out == "hello"

    # Verify SDK was called with cache_control on the cached block
    call_kwargs = fake_anthropic.messages.create.call_args.kwargs
    system_blocks = call_kwargs["system"]
    assert any(
        b.get("cache_control", {}).get("type") == "ephemeral"
        for b in system_blocks
    )

def test_complete_handles_image_inputs():
    fake_anthropic = MagicMock()
    fake_anthropic.messages.create.return_value = MagicMock(
        content=[MagicMock(text="extracted")]
    )
    c = ClaudeClient(client=fake_anthropic, model="claude-opus-4-7")
    out = c.complete(
        system="extract this",
        user_message="please extract",
        document_path="tests/fixtures/sample.pdf",
    )
    assert out == "extracted"
    call_kwargs = fake_anthropic.messages.create.call_args.kwargs
    user_msg = call_kwargs["messages"][0]
    assert user_msg["role"] == "user"
    # PDF should be wrapped as a document block
    content_blocks = user_msg["content"]
    assert any(b.get("type") == "document" for b in content_blocks)

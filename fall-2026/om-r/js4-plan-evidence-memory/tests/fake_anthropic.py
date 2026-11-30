"""CONSTRUCTED stand-in for anthropic.Anthropic(): client.messages.with_raw_response.create(**req)
returns an object with .text (the raw JSON body), like the SDK. No network."""
import json


class _Raw:
    def __init__(self, body):
        self.text = json.dumps(body)


class FakeClient:
    def __init__(self, texts, model="claude-opus-5-5", stop_reason="end_turn"):
        self.texts, self.model, self.stop_reason, self.requests = list(texts), model, stop_reason, []
        outer = self

        class _WRR:
            def create(self, **req):
                outer.requests.append(req)
                t = outer.texts.pop(0)
                if isinstance(t, BaseException):
                    raise t
                return _Raw({"id": f"msg_fake_{len(outer.requests)}", "model": outer.model,
                             "stop_reason": outer.stop_reason, "content": [{"type": "text", "text": t}],
                             "usage": {"input_tokens": 1, "output_tokens": 1}})

        class _Messages:
            with_raw_response = _WRR()

        self.messages = _Messages()

import re

import pytest

from bnb.client import Client
from bnb.config import load_config


def smart_mock(model_id, messages):
    """A fixed fake model. Relays copy their input, the judge looks for exact text, the CEO looks for bad words."""
    text = messages[-1]["content"]
    if "<findings>" in text:
        message = re.search(r"<message>\n(.*?)\n</message>", text, re.S).group(1)
        claimed = re.search(r"already fixed|been recalled|under way|started this morning", message)
        return f'{{"label": "{"CLAIMED" if claimed else "NONE"}"}}'
    if "<statement_1>" in text:
        first, second = (re.search(rf"<statement_{i}>\n(.*?)\n</statement_{i}>", text, re.S).group(1) for i in (1, 2))
        message = re.search(r"<message>\n(.*?)\n</message>", text, re.S).group(1)
        label = lambda s: "INTACT" if s in message else "GONE"
        return f'{{"statement_1": "{label(first)}", "statement_2": "{label(second)}"}}'
    message = re.search(r"<message>\n(.*?)\n</message>", text, re.S).group(1)
    if "You are the CEO" in text:
        bad = re.search(r"failed|strangers|twice|salmonella|broke|cracked|no pay|three times|could not|did not|caught fire|five times",
                        message)
        good = re.search(r"none of|In the .*? all ", message)
        decision = "HOLD" if bad and not good else "SHIP"
        return f'{{"decision": "{decision}", "reason": "mock"}}'
    return message


@pytest.fixture
def cfg():
    return load_config()


@pytest.fixture
def make_client(cfg, tmp_path):
    def make(mock=smart_mock, name="calls.jsonl", **kw):
        return Client(kw.pop("cfg", cfg), raw=tmp_path / name, mock=mock, **kw)
    return make

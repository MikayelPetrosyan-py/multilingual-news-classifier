import json

import numpy as np
from safetensors.numpy import save_file
from tokenizers import Tokenizer
from tokenizers.models import WordLevel
from tokenizers.pre_tokenizers import Whitespace

from newsdesk.model import NewsClassifier, is_configured


def test_static_pooling_and_unknown_tokens(tmp_path):
    tokenizer = Tokenizer(WordLevel({"[UNK]": 0, "football": 1, "election": 2}, unk_token="[UNK]"))
    tokenizer.pre_tokenizer = Whitespace()
    tokenizer.save(str(tmp_path / "tokenizer.json"))
    save_file({
        "token_table": np.array([[0, 0], [4, 0], [0, 4]], dtype=np.float16),
        "bias": np.array([0, 0], dtype=np.float32),
    }, str(tmp_path / "model.safetensors"))
    config = {
        "model_type": "statickd", "num_labels": 2, "vocab_size": 3,
        "id2label": {"0": "sport", "1": "politics"}, "max_tokens": 1024,
        "weights": {"file": "model.safetensors"},
        "tokenizer": {"file": "tokenizer.json", "unk_token": "[UNK]", "empty_input_token_id": 0},
    }
    (tmp_path / "config.json").write_text(json.dumps(config), encoding="utf-8")
    assert is_configured(tmp_path)
    model = NewsClassifier(tmp_path)
    scores = model.predict("football unknown")
    assert scores["sport"] > 0.98
    assert abs(sum(scores.values()) - 1) < 1e-9
    assert model.predict("unknown") == {"sport": 0.5, "politics": 0.5}

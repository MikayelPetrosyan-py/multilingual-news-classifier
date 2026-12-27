"""Local inference for the pretrained StaticKD IPTC news classifier."""

import argparse
import json
import os
from pathlib import Path

import numpy as np
from safetensors.numpy import load_file
from tokenizers import Tokenizer

ROOT = Path(__file__).resolve().parent.parent
MODEL_ID = "obikastanya/statickd-iptc"
REVISION = "15363a80f9b99e9f3906b389a0ffc2f112e5dee6"
FILES = ("config.json", "model.safetensors", "tokenizer.json")


def model_directory() -> Path:
    return Path(os.environ.get("NEWS_MODEL_DIR", ROOT / "artifacts" / "statickd")).resolve()


def is_configured(path: Path) -> bool:
    return all((path / name).is_file() for name in FILES)


class NewsClassifier:
    """Mean-pool the published token logits, add bias and apply softmax."""

    def __init__(self, path: Path):
        config = json.loads((path / "config.json").read_text(encoding="utf-8"))
        if config.get("model_type") != "statickd":
            raise ValueError("Expected a StaticKD model.")
        weights_file = config.get("weights", {}).get("file", "model.safetensors")
        tokenizer_config = config["tokenizer"]
        tokenizer_file = tokenizer_config.get("file", "tokenizer.json")
        weights = load_file(str(path / weights_file))
        self.table = weights["token_table"]
        self.bias = weights["bias"]
        self.labels = [config["id2label"][str(i)] for i in range(config["num_labels"])]
        if self.table.shape != (config["vocab_size"], len(self.labels)) or self.bias.shape != (len(self.labels),):
            raise ValueError("Model dimensions do not match the configuration.")
        self.tokenizer = Tokenizer.from_file(str(path / tokenizer_file))
        unknown_token = tokenizer_config.get("unk_token")
        self.unknown = self.tokenizer.token_to_id(unknown_token) if unknown_token else None
        self.empty_id = int(tokenizer_config.get("empty_input_token_id", 0))
        self.max_tokens = int(config["max_tokens"])

    def predict(self, text: str) -> dict[str, float]:
        ids = self.tokenizer.encode(text, add_special_tokens=False).ids[:self.max_tokens]
        if self.unknown is not None:
            ids = [i for i in ids if i != self.unknown]
        ids = ids or [self.empty_id]
        logits = self.table[ids].mean(axis=0, dtype=np.float32) + self.bias
        logits = logits.astype(np.float64)
        values = np.exp(logits - logits.max())
        return dict(zip(self.labels, (values / values.sum()).tolist()))


def main():
    parser = argparse.ArgumentParser(description="Download the pinned StaticKD model.")
    parser.add_argument("command", choices=["download"])
    args = parser.parse_args()
    if args.command == "download":
        from huggingface_hub import snapshot_download
        path = model_directory()
        snapshot_download(MODEL_ID, revision=REVISION, local_dir=str(path),
                          allow_patterns=[*FILES, "README.md"])
        if not is_configured(path):
            raise RuntimeError("The model download is incomplete.")
        print(f"Model ready at {path}")


if __name__ == "__main__":
    main()

"""M04 canonical frame-shell model import; public synthetic only."""
import json,os
from pathlib import Path


def load(path,output):
    s=json.loads(Path(path).read_text(encoding="utf-8"))
    if s.get("classification")!="SYNTHETIC_REFERENCE":
        repo=Path(__file__).resolve().parents[2]
        if os.environ.get("GITHUB_ACTIONS")=="true":
            raise ValueError("Private project sources forbidden in public CI")
        for name in (path,output):
            p=Path(name).resolve()
            if p==repo or repo in p.parents:
                raise ValueError("Private project input and output must be outside public checkout")
        if s.get("classification")!="PROJECT_SOURCE_DERIVED_UNVERIFIED":
            raise ValueError("Unsupported source classification")
    return s

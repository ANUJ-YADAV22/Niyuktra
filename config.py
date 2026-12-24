"""Local-only environment configuration."""
from pathlib import Path
import os
ROOT=Path(__file__).resolve().parent
def load_env():
    p=ROOT/".env"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.lstrip().startswith("#") or "=" not in line:continue
            key,val=line.split("=",1)
            if key.strip().isidentifier():os.environ.setdefault(key.strip(),val.strip().strip('"').strip("'"))

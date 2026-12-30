import os

def load_env() -> dict[str, str]:
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".env")
    env: dict[str, str] = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if "=" in line and not line.startswith("#"):
                    k, v = line.split("=", 1)
                    v = v.strip()
                    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                        v = v[1:-1]
                    env[k.strip()] = v
    env.update(os.environ)
    return env

ENV = load_env()

"""Data360 API entrypoint.

    uv run python -m data360.api
"""

import os

import uvicorn


def main() -> None:
    host = os.environ.get("APP_HOST", "127.0.0.1")
    port = int(os.environ.get("APP_PORT", "8000"))
    uvicorn.run("data360.api.app:create_app", factory=True, host=host, port=port)


if __name__ == "__main__":
    main()

from blossom.core.settings import McpSettings
from blossom.mcp.server import build_server


def main() -> None:
    settings = McpSettings()
    build_server(settings).run(transport="http", host=settings.host, port=settings.port)


if __name__ == "__main__":
    main()

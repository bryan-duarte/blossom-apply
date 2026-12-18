from fastapi import Request

from blossom.container import Container


def container_of(request: Request) -> Container:
    container: Container = request.app.state.container
    return container

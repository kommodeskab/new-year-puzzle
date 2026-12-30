import asyncio
import uvicorn

from src.certs import ensure_self_signed_cert
from src.config import HTTP_HOST, HTTP_PORT, HTTPS_PORT


class DualProtocolServer(uvicorn.Server):
    """Uvicorn server variant that shares signal handling cleanly in asyncio.gather."""

    def install_signal_handlers(self) -> None:
        return


async def run_dual_servers() -> None:
    cert_path, key_path = ensure_self_signed_cert()

    http_config = uvicorn.Config(
        "src.main:app",
        host=HTTP_HOST,
        port=HTTP_PORT,
        log_level="info",
    )
    https_config = uvicorn.Config(
        "src.main:app",
        host=HTTP_HOST,
        port=HTTPS_PORT,
        ssl_certfile=str(cert_path),
        ssl_keyfile=str(key_path),
        log_level="info",
    )

    http_server = DualProtocolServer(http_config)
    https_server = DualProtocolServer(https_config)
    await asyncio.gather(http_server.serve(), https_server.serve())


def main() -> None:
    try:
        asyncio.run(run_dual_servers())
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()

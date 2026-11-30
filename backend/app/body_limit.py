"""Refuse une demande de plus de 1 Mo (audit du 24 novembre 2026, point 33).

Une etude complete, avec deux scenarios, fait moins de 200 ko. Les textes ont aussi leur
longueur maximale (`exchange/limits.py`).

La limite porte sur les octets reellement recus : une demande envoyee par morceaux, sans
annoncer sa taille (`Content-Length`), est refusee elle aussi (revue de securite du
30 novembre 2026).
"""

from __future__ import annotations

from starlette.datastructures import Headers
from starlette.responses import PlainTextResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from .exchange.limits import MAX_BODY_BYTES

TOO_LARGE = "Demande trop volumineuse / Request too large."


class BodySizeLimit:
    """Lit la demande avant l'API, et s'arrete des que la limite est depassee."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        refusal = PlainTextResponse(TOO_LARGE, status_code=413)
        # Taille annoncee trop grande : refus sans rien lire.
        length = Headers(scope=scope).get("content-length")
        if length is not None and length.isdigit() and int(length) > MAX_BODY_BYTES:
            await refusal(scope, receive, send)
            return
        body = bytearray()
        more_body = True
        while more_body:
            message = await receive()
            if message["type"] == "http.disconnect":
                return  # le visiteur est parti : rien a calculer
            body += message.get("body", b"")
            if len(body) > MAX_BODY_BYTES:
                await refusal(scope, receive, send)
                return
            more_body = message.get("more_body", False)
        pending: list[Message] = [
            {"type": "http.request", "body": bytes(body), "more_body": False}
        ]

        async def replay() -> Message:
            """Rend a l'API la demande deja lue, puis la suite (deconnexion)."""
            return pending.pop() if pending else await receive()

        await self.app(scope, replay, send)

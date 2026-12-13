from typing import Any

from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import NotFound
from rest_framework.request import Request
from rest_framework.views import APIView


@extend_schema(exclude=True)
class ApiNotFoundView(APIView):
    """Catch-all for unknown `/api/...` URLs.

    Django's own 404 is an HTML page (or the debug page in DEBUG). Routing unknown API paths
    through DRF means they get the JSON error envelope like every other error.
    """

    authentication_classes: list[Any] = []
    permission_classes: list[Any] = []

    def initial(self, request: Request, *args: Any, **kwargs: Any) -> None:
        raise NotFound()

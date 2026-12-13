"""Test-only URLconf: one tiny view per exception type, so each mapping can be asserted."""

from typing import Any, NoReturn

from django.http import Http404
from django.urls import path, re_path
from rest_framework import exceptions, serializers
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from common.errors import AppError, ErrorCode
from common.views import ApiNotFoundView


class VersionConflictForTest(AppError):
    code = ErrorCode.VERSION_CONFLICT
    status_code = 409
    default_message = "Listing was changed by another request."


class TitleSerializer(serializers.Serializer[Any]):
    title = serializers.CharField(min_length=3)


class OkView(APIView):
    authentication_classes: list[Any] = []
    permission_classes: list[Any] = []

    def get(self, request: Request) -> Response:
        return Response({"ok": True})

    def post(self, request: Request) -> Response:
        serializer = TitleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.data)


def raiser(exc: Exception) -> type[APIView]:
    class RaisingView(APIView):
        authentication_classes: list[Any] = []
        permission_classes: list[Any] = []

        def get(self, request: Request) -> NoReturn:
            raise exc

    return RaisingView


urlpatterns = [
    path("api/ok/", OkView.as_view()),
    path("api/unauthenticated/", raiser(exceptions.NotAuthenticated()).as_view()),
    path("api/forbidden/", raiser(exceptions.PermissionDenied()).as_view()),
    path("api/missing/", raiser(exceptions.NotFound()).as_view()),
    path("api/django-404/", raiser(Http404()).as_view()),
    path("api/throttled/", raiser(exceptions.Throttled(wait=7.2)).as_view()),
    path("api/conflict/", raiser(VersionConflictForTest(details={"current_version": 7})).as_view()),
    path("api/boom/", raiser(RuntimeError("db password is hunter2")).as_view()),
    re_path(r"^api/", ApiNotFoundView.as_view()),
]

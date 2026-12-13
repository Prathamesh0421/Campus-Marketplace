from django.apps import AppConfig


class CommonConfig(AppConfig):
    name = "common"

    def ready(self) -> None:
        # Runs once, after settings are loaded and before any request is served.
        from .logging import configure_logging

        configure_logging()

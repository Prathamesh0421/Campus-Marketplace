from django.core.asgi import get_asgi_application

# DJANGO_SETTINGS_MODULE is deliberately not defaulted here: a container that forgot it
# should fail loudly at startup, not silently boot with development settings.
application = get_asgi_application()

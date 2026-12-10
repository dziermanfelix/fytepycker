import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
import backend.core.routing

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.core.settings')

django_asgi_app = get_asgi_application()

application = ProtocolTypeRouter({
    "http": django_asgi_app,
    "websocket": AuthMiddlewareStack(
        URLRouter(backend.core.routing.websocket_urlpatterns)
    ),
})

# Log ASGI application startup
print("[ASGI] Application configured with WebSocket support")
print("[ASGI] WebSocket routes:", backend.core.routing.websocket_urlpatterns)

"""
WSGI config for GreatKart project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/4.2/howto/deployment/wsgi/
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'GreatKart.settings')

if os.environ.get("PORTFOLIO_DEMO") == "1":
    from GreatKart.portfolio_demo import bootstrap
    bootstrap()
application = get_wsgi_application()

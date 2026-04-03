"""
ASGI config for medical_directory project.
"""

import os
from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'medical_directory.settings')
application = get_asgi_application()

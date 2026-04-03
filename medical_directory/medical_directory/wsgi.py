"""
WSGI config for medical_directory project.
"""

import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'medical_directory.settings')
application = get_wsgi_application()

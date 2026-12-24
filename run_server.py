import os
import threading
import webbrowser

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'qldiem.settings')

from django.core.management import call_command
from django.core.wsgi import get_wsgi_application
from waitress import serve

application = get_wsgi_application()

if __name__ == '__main__':
    call_command('migrate', interactive=False)
    threading.Timer(1.5, lambda: webbrowser.open('http://127.0.0.1:8000')).start()
    serve(application, host='127.0.0.1', port=8000)

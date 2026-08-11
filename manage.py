#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'teseracto.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    if sys.platform == 'win32':
        try:
            import asyncio.proactor_events as _proactor_events
            _origen = _proactor_events._ProactorBasePipeTransport._call_connection_lost

            def _call_connection_lost(self, exc):
                if isinstance(exc, ConnectionResetError):
                    return
                _origen(self, exc)

            _proactor_events._ProactorBasePipeTransport._call_connection_lost = _call_connection_lost
        except Exception:
            pass
    main()

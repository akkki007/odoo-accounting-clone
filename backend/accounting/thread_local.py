import threading

_thread_locals = threading.local()


def get_current_db_alias():
    """Get the current database alias from thread-local storage."""
    return getattr(_thread_locals, 'db_alias', 'default')


def set_current_db_alias(db_alias):
    """Set the current database alias in thread-local storage."""
    _thread_locals.db_alias = db_alias


def clear_current_db_alias():
    """Clear the current database alias from thread-local storage."""
    if hasattr(_thread_locals, 'db_alias'):
        del _thread_locals.db_alias

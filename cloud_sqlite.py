"""Drop-in sqlite3 wrapper: uploads after committed write transactions."""
import sqlite3 as _sqlite3
from sqlite3 import *  # noqa: F403
from cloud_store import save

class CloudConnection(_sqlite3.Connection):
    def __enter__(self):
        return super().__enter__()

    def __exit__(self, kind, value, traceback):
        dirty = self.total_changes > 0
        result = super().__exit__(kind, value, traceback)
        if kind is None and dirty:
            save()
        return result


def connect(database, *args, **kwargs):
    kwargs['factory'] = CloudConnection
    return _sqlite3.connect(database, *args, **kwargs)

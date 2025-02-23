from .storage.sqlite_storage import SQLiteStorage
from .storage.csv_storage import CSVStorage
from .storage.json_storage import JSONStorage

# Set default storage
default_storage = SQLiteStorage()

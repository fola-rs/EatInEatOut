# pytest runs this file automatically before any test.
# It points the app at a fresh temporary SQLite file so tests are isolated:
# they never read or pollute the real grocery.db.
import os
import tempfile

_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
os.environ["EATINEATOUT_DB"] = _tmp.name  # must be set BEFORE app.py is imported

import os
import sys
import importlib.util

from backend.config.settings import settings
from backend.config.constants import *
from backend.config.logging import logger

import types

# Dynamically register our local 'mcp/' directory as 'local_mcp' package in sys.modules
# without eager loading so tools can be imported on demand via 'local_mcp.tools.tools'.
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
mcp_path = os.path.join(project_root, "mcp")
if os.path.exists(mcp_path) and "local_mcp" not in sys.modules:
    mod = types.ModuleType("local_mcp")
    mod.__path__ = [mcp_path]
    mod.__file__ = os.path.join(mcp_path, "__init__.py")
    sys.modules["local_mcp"] = mod

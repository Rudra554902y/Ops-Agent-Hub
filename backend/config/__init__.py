import os
import sys
import importlib.util

# 1. Reorder sys.path: move project root and its subdirectories to the end of sys.path.
# This ensures that any standard libraries (like google-genai) import the official 'mcp'
# package from site-packages, rather than our local directory.
project_root = r"D:\Temporary storage\Ops Agent Hub"
project_paths = [p for p in sys.path if p == "" or project_root in p]
sys.path = [p for p in sys.path if p != "" and project_root not in p] + project_paths

# 2. Dynamically register our local 'mcp/' directory as 'local_mcp' in sys.modules.
# This allows us to load our local tools via 'local_mcp.tools.tools' without name conflicts.
mcp_path = os.path.join(project_root, "mcp")
if os.path.exists(mcp_path) and "local_mcp" not in sys.modules:
    spec = importlib.util.spec_from_file_location("local_mcp", os.path.join(mcp_path, "__init__.py"))
    if spec and spec.loader:
        local_mcp = importlib.util.module_from_spec(spec)
        sys.modules["local_mcp"] = local_mcp
        spec.loader.exec_module(local_mcp)

from backend.config.settings import settings
from backend.config.constants import *
from backend.config.logging import logger

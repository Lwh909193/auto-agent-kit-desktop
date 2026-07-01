"""检查 system_tools 当前状态"""
import sys
sys.path.insert(0, r"G:\Lynx-AI\backend")
from app.core.system_tools import TOOL_ROUTER, TOOL_DEFINITIONS

print(f"TOOL_ROUTER keys ({len(TOOL_ROUTER)}):")
for k in sorted(TOOL_ROUTER.keys()):
    print(f"  - {k}")

print(f"\nTOOL_DEFINITIONS count: {len(TOOL_DEFINITIONS)}")
for t in TOOL_DEFINITIONS:
    print(f"  - {t['function']['name']}")

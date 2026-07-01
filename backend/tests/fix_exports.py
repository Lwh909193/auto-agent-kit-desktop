"""更新 panels/index.ts 为 named exports"""
import os

panel_dir = r"G:\Lynx-AI\src\renderer\src\panels"
files = sorted(f for f in os.listdir(panel_dir) if f.endswith(".tsx") and f != "index.ts")
exports = [f'export {{ {f.replace(".tsx","")} }} from "./{f.replace(".tsx","")}"' for f in files]

with open(os.path.join(panel_dir, "index.ts"), "w", encoding="utf-8") as f:
    f.write("\n".join(exports) + "\n")

print(f"✅ index.ts 更新 ({len(exports)} exports)")
for e in exports:
    print(f"  {e}")

"""给面板文件加 export 关键字"""
import os, re

panel_dir = r"G:\Lynx-AI\src\renderer\src\panels"

for f in sorted(os.listdir(panel_dir)):
    if not f.endswith(".tsx") or f == "index.ts":
        continue
    path = os.path.join(panel_dir, f)
    with open(path, "r", encoding="utf-8") as fh:
        content = fh.read()
    
    # Replace "function PanelName(" with "export function PanelName("
    # Only the first function definition (the panel component itself)
    new_content = re.sub(r"^function (\w+)", r"export function \1", content, count=1)
    
    if new_content != content:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(new_content)
        print(f"✅ {f} — added export")
    else:
        print(f"   {f} — no change")

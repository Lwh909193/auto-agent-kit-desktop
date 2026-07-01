"""查找所有 API 路由"""
import ast, os, glob

api_dir = "app/api"
for f in sorted(glob.glob(f"{api_dir}/*.py")):
    name = os.path.basename(f)
    with open(f, encoding="utf-8") as fh:
        try:
            tree = ast.parse(fh.read())
        except:
            continue
    routes = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and hasattr(node.func, "attr") and node.func.attr in ["get", "post", "put", "delete"]:
            if node.args:
                path = node.args[0]
                if isinstance(path, ast.Constant):
                    routes.append((node.func.attr.upper(), path.value))
    if routes:
        print(f"\n{name}:")
        for method, path in routes:
            print(f"  {method:6s} {path}")

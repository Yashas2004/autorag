"""Copy generated results tables into README.md between markers (numbers are never typed by hand)."""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
readme = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
for name in ("summary", "bootstrap"):
    path = os.path.join(ROOT, "results", f"{name}.md")
    if not os.path.exists(path):
        continue
    body = open(path, encoding="utf-8").read().replace("# Results", "#### Run")
    readme = re.sub(rf"(<!-- {name}:start -->).*?(<!-- {name}:end -->)", lambda m: f"{m.group(1)}\n{body}\n{m.group(2)}",
                    readme, flags=re.S)
open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8").write(readme)
print("README updated")

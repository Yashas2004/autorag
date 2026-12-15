"""Copy generated results tables into README.md between markers (numbers are never typed by hand)."""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
readme = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
for name, rel in (("headline", "headline.md"), ("summary", "v1/summary.md"), ("bootstrap", "v1/bootstrap.md"),
                  ("summary_v2", "summary_v2.md"), ("bootstrap_v2", "bootstrap_v2.md")):
    path = os.path.join(ROOT, "results", rel)
    if not os.path.exists(path):
        continue
    body = open(path, encoding="utf-8").read().replace("# Results", "#### Run")
    readme = re.sub(rf"(<!-- {name}:start -->).*?(<!-- {name}:end -->)", lambda m: f"{m.group(1)}\n{body}\n{m.group(2)}",
                    readme, flags=re.S)
open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8").write(readme)
print("README updated")

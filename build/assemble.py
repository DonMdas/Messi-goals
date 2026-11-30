"""Inject data.json into template.html and write ../index.html (the page GitHub Pages serves)."""
import json, os
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "data.json"), encoding="utf-8").read()
json.loads(data)  # fail early on bad JSON
data = data.replace("</", "<\\/")
tpl = open(os.path.join(here, "template.html"), encoding="utf-8").read()
assert tpl.count("__DATA__") == 1
out_path = os.path.join(here, "..", "index.html")
open(out_path, "w", encoding="utf-8").write(tpl.replace("__DATA__", data))
print("wrote", os.path.normpath(out_path))

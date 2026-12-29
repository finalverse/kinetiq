"""Portable no-account avatar rehearsal using the private original actors."""
from pathlib import Path
from base64 import b64encode
from kinetiq.creator import loader
from kinetiq.world import vendor
from kinetiq.ferry.intent import encode

def library():
    return vendor(Path("_site/vendor/three")) + "\n" + loader(Path("dist/phase5/vendor/GLTFLoader.js")).decode()

if __name__=="__main__":
    models=[b64encode(Path(f"dist/phase8/assets/{i}.glb").read_bytes()).decode() for i in range(3)]
    js=Path("kinetiq/ward09.js").read_text()
    Path("dist/phase9/Avatar.html").write_text("""<!doctype html><html lang=en><meta charset=utf-8>
    <meta name=viewport content="width=device-width,initial-scale=1"><title>My avatar</title>
    <body style="background:#102228"><button onclick="openWardrobe()">Try another form</button>
    <script>"""+library()+"</script><script>const archive="+encode(dict(models=models)).decode()+";</script><script>"+js+"</script><script>openWardrobe()</script>")

#!/usr/bin/env python3
"""Verify the exact operator-supplied TGS and convert their static bezier paths
to native Android vector resources. Also ship the original compressed TGS."""
import base64
import gzip
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

assets = json.loads(r'''{"pear_hold":{"size":777,"hash":"ebe1dce3b059357ff68a6e67ef0df17e4f0c1473df3fc5bee8de4c5c4b8007f4","data":"H4sIAAAAAAACA5VX247iMAz9lzybKEnTS/o4P7AfgHhgF2ZBwwCisKsR4t/X6UBJ60NhFc0A7nFyfGwnzVkdfzeqtqT+qFrlutRekXo/qLowpNZ7VfPHbv/986+qc+tIra6f20/2We02C3ZZLBYtdt40yyPPOJ2R2sy/lof4/dw9Xm8X7WrHL1X7/gzNoX3ywQ5ntYv/5q3LB5uNuZA69GzRsu9ZpoZ4zNg+f2Bv+naelq5/s0t027WPmtV8v/ymHWnyb3Wj1fmeo17TqcusNqGy3SBX6Sy48j5mNHWV0cHcQQ6iMmfZWGS3UVJR6apKQFlE+UyH0oRuFFSWOnFjR4Z5Y7QLCSzHsMxrk9gKstbqdPqAUUzNuAGKmVmbBEU2GF2kjnmEVRkbk6g8CRUfwIYywkWFjDAAKSOESRmxtsITZwrCRNpFTLCEpEARJuoRwmRi4KIiyzAAUTEQJaoPaythMFOiM2DaRZfBEgIoUI9yRVjdkj9qFYACbSeFRS0skwRRMuNyd+Etex13tbhb0nRiC3axrhs+o4nNdW7TERW84isdQlV2oyKjTfeUv9PEOe1DkYy7c6FNnsTKBS5NHXrIIgsE2PbXHrLrng5IlT3aAw4+H6U1oMA7oCDagZ+qNeT1iFNwJFjedZUJI0Gzt+xDnWT2epRBBgXRWGG7WGFSqbHKkkmQM7+UzdH4QFE9Vup5tEkSRrM53jaoCUeK6v/a6ElGx9sGVdZYE8qqHWH2ZLcYkYwr7Jeqj4fTMr7Rte+XP07HzXq7VBd6/kJnc6/LdPPkNzpvdWWG+ynAlUbb0D/1pC9lealdejjGOhG+GCaNcFUEQ0HIVWVYOAiAux0eBefC9w6aifXapyeULVH9cEEE7QvvutEevMCbK2ewSAsU3rhTpDNBgmA/QPwAPSEBwyQ5KUC3PQJt0NJSahjIi7q8qjM6fGHipM4PKuElbXAlSKlf2QDeN6q9TroWO7gqas8CkY33RXQLbWd825x4upm4ITfH9ufPz3g/nV3+ARh6YwleDwAA"},"pear_major":{"size":854,"hash":"3c08b9ccc3c64049e7fe47ffe308d9b60fdafae4adbbc15dc1a926915cb853b1","data":"H4sIAAAAAAACA5VXXXIaMQy+i5+Nxr+79j72Aj0AwwMtpKEhgWFJOxmGu1fekMW2xEJHkwDaT7L0SbK9J3H81YtOS/FHdMJDC05I8XQQXaOk2OxFhx+7/efPv6Lz2kjxfPl8e0Wb1+Xv3QFtVqvVAF72/fqILucLKbbLj/UhfT+Njzdvq2G544foXOWiPwyPXtDiJHbp33KweUG1UmcpDoUuafaFZq4kygL1yxv6vtSjW3n5W5yT2W541D8v9+vPuFOc+Ft8hTXanhJj87mxGlQMehRpAtho2qss5NwEBVFdQYZFWaNR2dgvaWUTIIQMZBPKWYitiqM0sm0hM0NDhDmlwMQM5nmYdaAyXSO11pC7jzwKQ1OmQmFkWmdJSR0VNLmhT7BgUZll5SRh8QasppFdlNDIJkBpZGGURp5bYslXioWRspOc2BaiBCUY6UcWRgvDLkqqzCZAOoZFke7juaUwtlJkMtiykyljW4hBMf1IV2S7m8bPjQqDYsaOEsuNMC0Si6IVp7sL7tmbtKul3VLOZ7pBE21GcVbOtAevc0kMXvABYgztKEEqUONT/C5nxoCLTSZX4waUz3LFBqeqEV1HYaNkoi3XrqMbn1ZBtUXYVQzOT4ZVhYA7IAl0BN9lq47rVkzRSBLllVdaMEnCLJa9yROtXhEyU0ESaOqwXeowytRUZ9EiUM8PVXMyP6apbjN1P9usCJPVnB4bbggnmur/xuhORafHhuusqSGkXTsR2Z3dYoIy7LCfojse3tfpRjdcML+/H7ebt7U4y/sXOh0a0CE/Z61z4PLDzA2HtoeQ427AbIQ2x3lprQdd3/waByb35qXRuF8XgQzu8ILuM3F4CCHjuSoRbiKWpikuMsZYcLo80nD1+h6jWwe5Nz+4S1mUpeNxWP2CgpZdltryWWjXluQFnhWd0qhqRkj+Otpm6NNnUm9iGnze0s44nGujmkyykwPPZ5N3e4sToKFgfriuXJr6c5tREHJ33qFRCwGXGsXaymhmIet3FCRtZvAuU/AYrjOwu57jVcZeFxn/l+MrTVUSeJ14IImaLz1J10OleGTcn7ZieHk0A7Z6MQQXpJY6vR1y75yDx2/bd3S3IG/E/XH4+eM1vY0uzv8AFhAqCU4PAAA="},"pear_official":{"size":808,"hash":"c5b02bf49825acacc1530da3fef2ac51df7c29193f56aafc2d93ece7fdd9e2c1","data":"H4sIAAAAAAACA41W227jIBD9lRXPZMRlwNg/0Mfd9ygP7ibdRk2byE53VUX59x1IisHQJhk1qeHMhcNwzIkd/4ysk5z9ZR0z0AAyzp4G1lnB2fbAOvrZHy6P/1hnpOLs+fr79ko+vzb98DD0r+S2Xq8Dvh/HzZGiLlec7fqPzeD/P8Xp7ds6ZDx+sA7LKOMQZl/I6cT2/qsPbi80LMSZsyEb8yOHbGQpONmKxvsvxsd8nMLy69/q7N32YWp87g+bS+m+VHpmn2VF35PnbblUGsG4VkTjSoNqUtMrvlQN8SsnlKzDtG6gVdxpaJxMjKZQOEBtJ8M6TDlQ6RitTYOxqWcd1iCIEME5yAozvFjkF7D5IquJLmusTpVrrC+88Jyoq02V5JfFe1ixlVXYhahqopLqKqzYt/rCS1ikrmyeKvk1WGUry0SxGSpTtXaqLLzWnFfqyimSi60/Tf6U8uVCItWt209DyRdSQ5sl8MflAr9+gwgo6ZrE3Aw1D6N4max0yWJaxynXHJQH0S0vMlXqLUPPQJVl8yJVxWdGQlIwMb33TJcF36b4PiYKhm8VfCcTRU/cYvh7Ir6j+GZP3NNsxPRv1h2H941/s4R33c/34277tmFnfvvFIkk40BqMdtFXm8pEkCPbgNbZm8W10GDq6WF06GyutorUTcqZ6KhWkF5l4UhFcK6oLQIlzsRfGVBhbo7nRcyAkiDaNI8WAtq0HC8sWhhaXaaBVoJsU1HzMEX1ZNKtjSKdS8oI0dDrZ+KKnHYQdEpWCKepYJxUsLYXFsFhyt2nhi1I8JUW0fjC86HjR7XOTN1nQCqRfNBwaqvJW6gErSHrt8aE4POxKXieWJMqLxSgUxjNOJzgCoS0bTQnzfxcOmFSySPvJBZpqQWT7qBpZ6pz8aTLJgobjcgsEscss4iKaqI6rW5MNLTTEpDOMrpoDb3DId04VNMhlQKMSZi2nN6gmL4tm4hV0GSNI4lKSa1pk63Tk0oUPVBu81368LRj4darAja70ZICCdpLy6WXTwi329qdObtk/3jcvVP4VXHBH4/h8fHVX6tX5/8ICpF2HQwAAA=="}}''')
root = Path("TMessagesProj/src/main/res")
def num(x):
    return f"{x:.8f}".rstrip("0").rstrip(".") or "0"
def xy(point):
    return ",".join(num(x) for x in point)
def plus(a,b):
    return [a[0]+b[0], a[1]+b[1]]
for name, entry in assets.items():
    raw=base64.b64decode(entry["data"],validate=True)
    assert len(raw) == entry["size"], name
    assert hashlib.sha256(raw).hexdigest() == entry["hash"], name
    doc=json.loads(gzip.decompress(raw))
    assert doc["w"]==doc["h"]==512 and not doc["assets"] and len(doc["layers"])==1
    layer=doc["layers"][0]
    assert layer["ty"]==4 and layer["bm"]==0 and layer["ks"] == {
        "o":{"a":0,"k":100}, "r":{"a":0,"k":0},
        "p":{"a":0,"k":[0,0,0]}, "a":{"a":0,"k":[0,0,0]},
        "s":{"a":0,"k":[100,100,100]}
    }
    shapes=layer["shapes"]
    assert shapes[-1]["ty"]=="fl" and shapes[-1]["r"]==2
    assert shapes[-1]["c"]["a"]==0 and shapes[-1]["o"]=={"a":0,"k":100}
    rgba=shapes[-1]["c"]["k"]
    assert len(rgba)==4 and rgba[3]==1
    color="#"+"".join(f"{round(c*255):02X}" for c in rgba[:3])
    pathdata=[]
    for shape in shapes[:-1]:
        assert shape["ty"]=="sh" and shape["ks"]["a"]==0
        path=shape["ks"]["k"]
        assert path["c"] and len(path["i"])==len(path["v"])==len(path["o"])
        verts,inc,out=path["v"],path["i"],path["o"]
        pathdata.append("M"+xy(verts[0]))
        for i in range(len(verts)):
            j=(i+1)%len(verts)
            pathdata.append("C"+xy(plus(verts[i],out[i]))+" "+xy(plus(verts[j],inc[j]))+" "+xy(verts[j]))
        pathdata.append("Z")
    # The outer and cutout contours are oppositely wound, so nonzero filling
    # also produces the exact hole on older API levels.
    assert len(shapes)==3
    svg='<?xml version="1.0" encoding="utf-8"?>\n<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="24dp" android:height="24dp" android:viewportWidth="512" android:viewportHeight="512">\n    <path android:fillColor="'+color+'" android:pathData="'+" ".join(pathdata)+'"/>\n</vector>\n'
    ET.fromstring(svg)
    raw_path=root/"raw"/(name+"_bundled.tgs")
    vec_path=root/"drawable"/(name+"_bundled.xml")
    raw_path.write_bytes(raw)
    vec_path.write_text(svg)
    print("Verified original PearGram badge:",name,entry["hash"])

file=Path("TMessagesProj/src/main/java/org/telegram/ui/Components/AnimatedEmojiDrawable.java")
s=file.read_text()
before="""    @Override
    public void draw(@NonNull Canvas canvas) {
        if (imageReceiver == null) {
            return;
        }
        imageReceiver.setImageCoords(getBounds());
        imageReceiver.setAlpha(alpha);
        imageReceiver.draw(canvas);
    }

    public void draw(Canvas canvas, Rect drawableBounds, float alpha) {
        if (imageReceiver == null) {
            return;
        }
        imageReceiver.setImageCoords(drawableBounds);
        imageReceiver.setAlpha(alpha);
        imageReceiver.draw(canvas);
    }"""
after="""    private Drawable pearBundledBadge;
    private int pearBundledBadgeResource;

    /**
     * The server still supplies the document ID. Only the artwork for PearGram's
     * known IDs is local; no account can gain or keep a removed verification here.
     * Render the exact bundled contours rather than waiting on a media download.
     */
    private boolean drawPearBundledBadge(Canvas canvas, Rect bounds, float drawAlpha) {
        final long id = getDocumentId();
        final int resource;
        if (id == 6931745268123697211L || id == 6931745268123697241L) {
            resource = org.telegram.messenger.R.drawable.pear_major_bundled;
        } else if (id == 6931745268123697212L || id == 6931745268123697242L) {
            resource = org.telegram.messenger.R.drawable.pear_hold_bundled;
        } else if (id == 6931745268123697243L) {
            resource = org.telegram.messenger.R.drawable.pear_official_bundled;
        } else {
            return false;
        }
        // Document IDs are local to the pinned PearGram server, not other accounts.
        if (!org.telegram.owpengram.OwpengramServers.ID_OWPENGRAM.equals(
                org.telegram.owpengram.OwpengramServers.getServerIdForAccount(currentAccount))) {
            return false;
        }
        if (pearBundledBadge == null || pearBundledBadgeResource != resource) {
            Drawable loaded = org.telegram.messenger.ApplicationLoader.applicationContext.getDrawable(resource);
            if (loaded == null) return false;
            pearBundledBadge = loaded.mutate();
            pearBundledBadgeResource = resource;
        }
        pearBundledBadge.setBounds(bounds);
        // Keep the supplied original blue; profile tinting must not recolor the badge.
        pearBundledBadge.setAlpha(Math.max(0, Math.min(255, Math.round(255 * drawAlpha))));
        pearBundledBadge.draw(canvas);
        return true;
    }

    @Override
    public void draw(@NonNull Canvas canvas) {
        if (drawPearBundledBadge(canvas, getBounds(), alpha)) return;
        if (imageReceiver == null) {
            return;
        }
        imageReceiver.setImageCoords(getBounds());
        imageReceiver.setAlpha(alpha);
        imageReceiver.draw(canvas);
    }

    public void draw(Canvas canvas, Rect drawableBounds, float alpha) {
        if (drawPearBundledBadge(canvas, drawableBounds, alpha)) return;
        if (imageReceiver == null) {
            return;
        }
        imageReceiver.setImageCoords(drawableBounds);
        imageReceiver.setAlpha(alpha);
        imageReceiver.draw(canvas);
    }"""
assert s.count(before)==1, "O11 badge rendering context mismatch"
file.write_text(s.replace(before,after,1))
print("PearGram local verification artwork renderer installed")

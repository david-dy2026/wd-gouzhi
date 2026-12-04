#!/usr/bin/env python3
"""Pack ordered, reviewed PNG/JPEG sections into one continuous PDF page."""
import argparse
import hashlib
import json
from pathlib import Path

def build(manifest, output, page_width=500, margin=20):
    from PIL import Image
    from reportlab.pdfgen import canvas
    from reportlab.lib.utils import ImageReader
    from pypdf import PdfReader
    data = json.loads(manifest.read_text(encoding="utf-8"))
    sections = data["sections"]
    if not sections or page_width <= 2*margin or margin < 0:
        raise ValueError("empty sections or invalid page size")
    content_width = page_width-2*margin
    seen_ids, seen_pixels, images = set(), set(), []
    for section in sections:
        ident = section["id"]
        if ident in seen_ids:
            raise ValueError(f"duplicate section id: {ident}")
        seen_ids.add(ident)
        src = manifest.parent / section["file"]
        with Image.open(src) as original:
            original.load()
            rgba = original.convert("RGBA")
            background = Image.new("RGBA", rgba.size, "white")
            background.alpha_composite(rgba)
            im = background.convert("RGB")
        sha = hashlib.sha256(im.tobytes()+str(im.size).encode()).hexdigest()
        if sha in seen_pixels and not section.get("allow_duplicate",False):
            raise ValueError(f"duplicate image content at {ident}; inspect before allowing")
        seen_pixels.add(sha)
        dpi = im.width/content_width*72
        if dpi < data.get("min_dpi",140):
            raise ValueError(f"{ident}: only {dpi:.1f} dpi; render a clearer source or reduce page width")
        images.append((section,im,content_width*im.height/im.width,sha,dpi))
    height = 2*margin+sum(item[2] for item in images)
    if height > 14400 or page_width > 14400:
        raise ValueError("single page exceeds 14400 pt compatibility limit; compact layout or reduce page width")
    output.parent.mkdir(parents=True,exist_ok=True)
    c = canvas.Canvas(str(output),pagesize=(page_width,height),pageCompression=1)
    c.setTitle(data.get("title","完整版长图"))
    y = height-margin
    report = []
    for section,im,h,sha,dpi in images:
        y -= h
        c.drawImage(ImageReader(im),margin,y,width=content_width,height=h)
        report.append({"id":section["id"],"source":section["file"],"top":y+h,"bottom":y,
                       "pixel_sha256":sha,"effective_dpi":round(dpi,1)})
    c.showPage();c.save()
    if len(PdfReader(output).pages) != 1 or abs(y-margin)>0.001:
        raise ValueError("PDF page/layout integrity check failed")
    result={"pdf":output.name,"pages":1,"page_points":[page_width,height],"sections":report,
            "sha256":hashlib.sha256(output.read_bytes()).hexdigest(),
            "visual_review":"required: render and inspect actual PDF before delivery"}
    output.with_suffix(".check.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return result

if __name__ == "__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("manifest",type=Path);ap.add_argument("output",type=Path)
    ap.add_argument("--page-width",type=float,default=500)
    ap.add_argument("--margin",type=float,default=20)
    a=ap.parse_args()
    print(json.dumps(build(a.manifest,a.output,a.page_width,a.margin),ensure_ascii=False,indent=2))

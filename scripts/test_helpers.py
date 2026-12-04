#!/usr/bin/env python3
"""Small regression tests for accounting and PDF packaging, using synthetic data."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from audit_stitches import audit

class LedgerTests(unittest.TestCase):
    def ledger(self):
        return {"rows":[
            {"id":"base","input":0,"steps":[{"op":"start_sc","count":6}],"expected":6},
            {"id":"expand","from":"base","input":6,"steps":[{"op":"inc","count":6}],"expected":12},
            {"id":"holes","from":"expand","input":12,"steps":[{"op":"sc","count":3},{"op":"chain","count":4},{"op":"skip","count":3},{"op":"sc","count":3},{"op":"chain","count":4},{"op":"skip","count":3}],"expected":14}
        ],"anchors":[{"row":"holes","first":[4,5],"second":[11,12],"offset":7,"opposite":True}]}
    def test_chain_skip_and_anchors(self):
        self.assertEqual(audit(self.ledger())["rows"]["holes"]["output"],14)
    def test_wrong_total_rejected(self):
        d=self.ledger();d["rows"][-1]["expected"]=12
        with self.assertRaises(ValueError):audit(d)
    def test_wrong_parent_rejected(self):
        d=self.ledger();d["rows"][1]["input"]=8
        with self.assertRaises(ValueError):audit(d)
    def test_wrong_anchor_rejected(self):
        d=self.ledger();d["anchors"][0]["second"]=[10,11]
        with self.assertRaises(ValueError):audit(d)
    def test_unknown_symbol_rejected(self):
        d=self.ledger();d["rows"][0]["steps"][0]["op"]="unclear_handwriting"
        with self.assertRaises(ValueError):audit(d)
    def test_nested_repeat_and_decrease(self):
        d={"rows":[{"id":"decrease","input":18,"steps":[{"repeat":6,"steps":[{"op":"sc"},{"op":"dec"}]}],"expected":12}]}
        self.assertEqual(audit(d)["rows"]["decrease"]["output"],12)
    def test_shared_edge_count(self):
        d=self.ledger();d["joins"]=[{"topology":"shared-edges-removed","base":36,"parts":[{"stitches":15,"shared":3,"count":4}],"expected":72}]
        self.assertEqual(audit(d)["joins"][0]["output"],72)
        d["joins"][0]["expected"]=84
        with self.assertRaises(ValueError):audit(d)

class PDFTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        from PIL import Image
        Image.new('RGB',(1000,600),'#f0e0cc').save(self.root/'a.png')
        Image.new('RGB',(1000,900),'#d0dfef').save(self.root/'b.png')
    def tearDown(self):self.temp.cleanup()
    def manifest(self,sections):
        p=self.root/'manifest.json';p.write_text(json.dumps({'title':'Synthetic QA','sections':sections}));return p
    def test_one_page_and_end_position(self):
        from long_pdf import build
        r=build(self.manifest([{'id':'a','file':'a.png'},{'id':'b','file':'b.png'}]),self.root/'test.pdf')
        self.assertEqual(r['pages'],1);self.assertAlmostEqual(r['sections'][-1]['bottom'],20)
    def test_duplicate_image_rejected(self):
        from long_pdf import build
        with self.assertRaises(ValueError):
            build(self.manifest([{'id':'a','file':'a.png'},{'id':'b','file':'a.png'}]),self.root/'bad.pdf')
    def test_excessive_length_rejected(self):
        from long_pdf import build
        ss=[{'id':str(i),'file':'b.png','allow_duplicate':True} for i in range(40)]
        with self.assertRaises(ValueError):build(self.manifest(ss),self.root/'bad.pdf')

if __name__ == '__main__':unittest.main()

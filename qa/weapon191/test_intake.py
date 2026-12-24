import io
import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from intake import SPECS, validate_pair, check_package, checksum, check_prop, alpha_check, load_image

ROOT=Path(__file__).resolve().parents[2]


def encoded(im, fmt='PNG'):
    out=io.BytesIO();im.save(out,format=fmt,lossless=True);return out.getvalue()


def fixture(code):
    # ONLY existing shipped canonical prop pixels; resize/clean in memory to
    # exercise incoming-file validators. These are not new assets or mock art.
    s=SPECS[code];im=Image.open(ROOT/s['path']).convert('RGBA')
    assert list(im.size)==s['size']
    im=im.resize([round(x*512/max(im.size)) for x in im.size],Image.Resampling.NEAREST)
    im.putalpha(im.getchannel('A').point(lambda a:a if a>8 else 0))
    icon=im.copy();icon.thumbnail((244,244),Image.Resampling.NEAREST)
    canvas=Image.new('RGBA',(256,256));canvas.paste(icon,((256-icon.width)//2,(256-icon.height)//2))
    prop,icon=encoded(im),encoded(canvas)
    meta={'version':1,'id':code,'base':s['base'],'propSha256':checksum(prop),'iconSha256':checksum(icon),**{k:[v*d for v,d in zip(s[k],im.size)] for k in ('grip','tip')}}
    return prop,icon,meta,im,canvas


class IntakeTests(unittest.TestCase):
    def test_existing_base_fixtures(self):
        for code in SPECS:
            with self.subTest(code=code):
                prop,icon,meta,im,canvas=fixture(code)
                report=validate_pair(prop,icon,meta,code)
                self.assertLessEqual(report['decodedPropBytes'],512*512*4)
                p,i=encoded(im,'WEBP'),encoded(canvas,'WEBP')
                optimized=validate_pair(p,i,{**meta,'propSha256':checksum(p),'iconSha256':checksum(i)},code,optimized=True)
                self.assertEqual(report['size'],optimized['size'])
    def test_missing_and_complete_package(self):
        with tempfile.TemporaryDirectory() as name:
            path=Path(name)
            with self.assertRaises(ValueError):check_package(path)
            for code in SPECS:
                prop,icon,meta,*_=fixture(code)
                (path/f'{code}_PROP.png').write_bytes(prop);(path/f'{code}_ICON.png').write_bytes(icon);(path/f'{code}.json').write_text(json.dumps(meta))
            self.assertEqual(len(check_package(path)['items']),4)
            (path/'extra.png').write_bytes(prop)
            with self.assertRaises(ValueError):check_package(path)
            (path/'extra.png').unlink();(path/f'{code}.json').unlink()
            with self.assertRaises(ValueError):check_package(path)
    def test_metadata_failures(self):
        code=next(iter(SPECS));prop,icon,meta,im,_=fixture(code)
        for bad in [{'id':'new_item'},{'base':'wrong'},{'version':True},{'propSha256':'bad'},{'iconSha256':'bad'},{'grip':[float('nan'),0]},{'tip':[True,False]},{'tip':[-1,0]},{'tip':[im.width,0]},{'grip':meta['tip'],'tip':meta['grip']},{'tip':[meta['tip'][0]-15,meta['tip'][1]]},{'path':'../../private'}]:
            with self.subTest(bad=bad),self.assertRaises(ValueError):validate_pair(prop,icon,{**meta,**bad},code)
    def test_invalid_images(self):
        code=next(iter(SPECS));prop,icon,meta,im,canvas=fixture(code)
        empty=im.copy();empty.putalpha(0);opaque=im.copy();opaque.putalpha(255)
        speck=im.copy();speck.putpixel((0,0),(255,255,255,9));faint=im.copy();faint.putpixel((0,0),(255,255,255,1))
        shifted=im.rotate(90);wrong_aspect=im.resize((350,512));wrong_dim=im.resize((500,500));wrong_mode=im.convert('RGB')
        wrong_landmark=im.copy();g=tuple(round(x) for x in meta['grip']);wrong_landmark.putpixel(g,(0,0,0,0))
        for img in [empty,opaque,speck,faint,shifted,wrong_aspect,wrong_dim,wrong_mode,wrong_landmark]:
            p=encoded(img)
            with self.subTest(img=img.mode,size=img.size),self.assertRaises(ValueError):validate_pair(p,icon,{**meta,'propSha256':checksum(p)},code)
        for raw in [b'',prop[:100],b'NOT AN IMAGE',encoded(im,'WEBP')]:
            with self.assertRaises(ValueError):load_image(raw,kind='PROP')
        with self.assertRaises(ValueError):load_image(encoded(canvas.resize((255,256))),kind='ICON')

if __name__=='__main__':unittest.main(verbosity=2)

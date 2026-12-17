"""Offline, per-job font verification. Only inspect known files in selected locations."""
from pathlib import Path
from functools import lru_cache
from io import BytesIO
import os, hashlib, json, argparse, zipfile, stat
from PIL import ImageFont,features
from fontTools.ttLib import TTFont

ALIASES=dict(mirza='Mirza-Bold.ttf',lateef='Lateef-ExtraBold.ttf',lateef_bold='Lateef-Bold.ttf',scheh='ScheherazadeNew-Bold.ttf',harm='Harmattan-Bold.ttf')
ORIGINAL_FONT_SHA256 = {
    "Lateef-Bold.ttf": "eee405eeb4e81491b0b659fb40dc016765292022d74406c616f72501e160afe2",
    "Lateef-ExtraBold.ttf": "ee6406b63af32993054b1f7e2d6ff0fd7c91c409b0d4818bb1d686f709f0cdff",
    "ScheherazadeNew-Bold.ttf": "91363517a63dbc7448b5814226d33d845b26b32a461cd159ea0b3f23c7effd2d",
    "Harmattan-Bold.ttf": "eb9de49ecb72d34e14c768bea6f9a7831f6bd2c15b062fcc2bb17b0ac967bc67",
    "Mirza-Bold.ttf": "306b412a39d9f93ca840c13ca62300eb5c7712e2afa94bd7ef2272b51131be6d",
}
DATA={}
PATHS={}
def require():
    if len(DATA)!=5: raise RuntimeError('Run font_gate.check() successfully before rendering. All five original fonts are mandatory.')
def key(path):
    require()
    name=Path(path).name
    if name not in DATA or str(path) not in (name,PATHS[name]):
        raise ValueError('Unverified font: '+str(path))
    return name

@lru_cache(128)
def _face(name,size):
    return ImageFont.truetype(BytesIO(DATA[name]),size,layout_engine=ImageFont.Layout.RAQM)
def face(path,size): return _face(key(path),size)
@lru_cache(5)
def _codes(name):
    with TTFont(BytesIO(DATA[name])) as f: return frozenset(f.getBestCmap())
def codes(path):return _codes(key(path))
def coverage(path,text):
    absent=sorted({f'U+{ord(c):04X}' for c in text if ord(c) not in codes(path) and c not in '\u200c\u200d\u200e\u200f\u2066\u2067\u2068\u2069'})
    if absent:raise ValueError('Unsupported characters in '+Path(path).name+': '+', '.join(absent)+'. Select another verified original or ask for revised copy.')
def check(extra=None):
    DATA.clear(); PATHS.clear(); _face.cache_clear(); _codes.cache_clear()
    roots=[]
    log=[]; verified={}; searched=[]
    def accept(name,data,location):
        h=hashlib.sha256(data).hexdigest()
        if h!=ORIGINAL_FONT_SHA256[name]:
            log.append(dict(path=location,actual=h,expected=ORIGINAL_FONT_SHA256[name]));return
        DATA[name]=data; PATHS[name]=location; verified[name]=h
    import base64,zlib
    folder=Path(__file__).resolve().parent.parent/'assets'/'fonts'
    searched.append(str(folder))
    for name in ORIGINAL_FONT_SHA256:
        asset=folder/(name+'.z.txt')
        try:
            with asset.open('rb') as f:
                encoded=f.read(1000001)
            if len(encoded)>1000000: raise ValueError('Oversized resource')
            dec=zlib.decompressobj()
            raw=dec.decompress(base64.b64decode(encoded.strip(),validate=True),1000001)
            if not dec.eof or dec.unused_data or len(raw)>1000000: raise ValueError('Invalid compressed font')
            accept(name,raw,str(asset))
        except (OSError,zlib.error,ValueError) as exc:
            log.append(dict(path=str(asset),error=str(exc)))
    missing=[n for n in ORIGINAL_FONT_SHA256 if n not in DATA]
    ok=not missing and features.check('raqm')
    if ok:
        for n in DATA:face(n,48).getbbox('سنڌي',language='sd',direction='rtl')
    result=dict(status='ok' if ok else ('missing_fonts' if missing else 'missing_raqm'),tier='original_5_verified' if ok else 'blocked',verified_original_count=len(DATA),verified_original_paths=PATHS.copy(),sha256=verified,missing_original=missing,rejected_original=log,searched_dirs=searched,fallback_used=False,fallback_disclosed=False,disclosure=None if ok else 'No rendering. Restore the complete bundled skill with its five original fonts, or use a RAQM-enabled environment.',resolved={k:PATHS[n] for k,n in ALIASES.items()} if ok else {})
    if not ok:DATA.clear();PATHS.clear()
    return result
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--font-dir',action='append')
    r=check(a.parse_args().font_dir);print(json.dumps(r));raise SystemExit(0 if r['status']=='ok' else 2)

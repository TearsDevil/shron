import json,base64,io,urllib.request
from PIL import Image
sources=[["art_043_herbal_remedies_bandages_set.png","51039d22e2470bdce43be179c4f85178c1be0215"],["art_043_professions_emblems_set.png","bddd8966ec557fa2dd0b58317f63d0b2c7475daa"],["art_043_bg_forge_carpenter_workshop.jpg","9e20bf336f0eb5e8549afd5bc8035b921b4ba7e0"],["art_043_portraits_smith_herbalist_seer.jpg","c2de53d181101ffc072827e6de0ec875179a4d57"],["art_043_armor_travel_clothing_set.png","5b542ca384430a3326917f8745544d7f9fe24eab"],["art_043_weapons_progression_set.png","61daae9a565270bad8cc937a5f5580bd8a86c685"],["art_043_bg_herbalist_workshop.jpg","4f312dc434c0fb5016acd2cc1bc059c8f0d72c07"],["art_043_tools_smith_carpenter_knife.png","6d73c2780d47e745fccaf722c7b1e393dec23ca1"]]
def emit(key,img,quality=68):
    buf=io.BytesIO()
    img.save(buf,'WEBP',quality=quality)
    data=base64.b64encode(buf.getvalue()).decode()
    for k in range(0,len(data),2500):
        print('WEB043',key,data[k:k+2500])
for index,(name,sha) in enumerate(sources):
    url='https://api.github.com/repos/TearsDevil/shron/git/blobs/'+sha
    raw=base64.b64decode(json.load(urllib.request.urlopen(url))['content'])
    img=Image.open(io.BytesIO(raw))
    print('SOURCE043',index,img.size,img.mode)
    for key,box in json.load(open('docs/043/atlas.json'))[index]['xyxy'].items():
        tile=img.crop(box)
        size=420 if key in ('herbs','forge') else 154 if key.startswith('master') else 100
        tile.thumbnail((size,size),Image.Resampling.LANCZOS)
        emit(key,tile,75)

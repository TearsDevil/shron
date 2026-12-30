"""Only current witnessed stage, closed accepted visual derivatives."""
from app.core.config import settings
P="/assets/art346-private/"
SCENES={
 ("ADV_325_FELIX_DEBT","F01"):"felix_notice",
 ("ADV_325_FELIX_DEBT","F12"):"ferry_assembly",
 **{("ADV_327_LAST_STREET",n):"last_street" for n in ("T01","T02","T03")},
 **{("ADV_327_LAST_STREET",n):"praskovya_under_deck" for n in ("T04","T10")},
 ("ADV_329_AGLAYA","A03"):"storehouse"}
SCENES342={
 ("ADV_329_AGLAYA","A01"):"aglaya_well",
 ("ADV_329_AGLAYA","A04"):"aglaya_weight",
 ("ADV_336_BREAD","B05"):"bread_cart",
}
PORTRAITS={
 **{("ADV_325_FELIX_DEBT",n):("varvara","Варвара") for n in ("F04","F06")},
 ("ADV_327_LAST_STREET","T08"):("lavr","Лавр"),
 **{("ADV_327_LAST_STREET",n):("praskovya","Прасковья") for n in ("T04","T10")},
 **{("ADV_329_AGLAYA",n):("aglaya","Аглая") for n in ("A01","A05")},
 ("ADV_329_AGLAYA","A03"):("efimiya","Ефимия")}
def current(story,scene,saved):
    if not settings.enable_art346:return {}
    key=(story,scene)
    if key==("ADV_329_AGLAYA","A03") and "FLAG_FAMILIES" not in saved.get("flags",()):return {}
    result={}
    if n:=SCENES342.get(key):result["art165"]={"src":"/assets/art342-private/scenes/"+n+".webp","effects":[],"roadScene":True}
    elif n:=SCENES.get(key):result["art165"]={"src":P+"scenes/"+n+".webp","effects":[],"roadScene":True}
    if n:=PORTRAITS.get(key):result["portrait245"]={"src":P+"npc/"+n[0]+".webp","name":n[1]}
    return result

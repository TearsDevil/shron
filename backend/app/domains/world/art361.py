"""Private verified derivatives; exact current scene mapping only."""
from app.core.config import settings
P='/assets/art361-private/'
SCENES={
 ('ADV_353_CAMPAIGN','P1'):'pot_roots',('ADV_353_CAMPAIGN','P2'):'avdotya_inspects',('ADV_353_CAMPAIGN','P3'):'carpenter_saw',
 ('ADV_354_CAMPAIGN','M1'):'watermeter_hut',('ADV_357_D','D1'):'pear_courtyard',
 **{('ADV_357_D',k):'pear_iron_ring' for k in ('D2_hunter','D2_craftsman','D2_fisherman')},('ADV_357_D','D3_herbalist'):'gardener_cuttings',
 ('ADV_359_CAMPAIGN','F1'):'paired_clay_shards',('ADV_359_CAMPAIGN','F2'):'last_carts',('ADV_359_CAMPAIGN','F3'):'gate_mechanism',
}
def current(story,stage,saved):
 if not settings.enable_art346:return None
 n=SCENES.get((story,stage))
 if story=='ADV_354_CAMPAIGN' and stage=='M3' and 'FLAG_CAM396_dry' in saved.get('flags',()):n='two_channels'
 return {'src':P+n+'.webp','effects':[],'roadScene':True} if n else None

"""Private scene art only. No new flags, checks, RNG or game effects.
Only a scene the server has already reached gets its corresponding key.
Artwork with a physically alive Felix is never projected after his death."""
from . import felix212

GREEN="felix214/portrait.webp"
GHOST="felix214/ghost.webp"
def emotion(key):
    return "felix214/emotions/"+key+".webp"

# The approved source is a *standing person* in front of the cart, not a
# concealed coffin silhouette. F01 (before first introduction) remains
# old neutral graveyard; F04 at the gate and F18 at porch stay their own
# backgrounds. M03 is the witnessed account of all three bands together;
# M01/M02 only introduce the predicament, not the finished confrontation.
SCENES={
    "F02":"FUNERAL_CART","F03":"FUNERAL_CART","F25":"FUNERAL_CART",
    "F05":"FUNERAL_LEDGER","F06":"FUNERAL_LEDGER",
    "F11":"FUNERAL_LEDGER","F12":"FUNERAL_LEDGER",
    "F16":"FUNERAL_CRYPT","F17":"FUNERAL_CRYPT",
    "F26":"FUNERAL_BURIED",
    "M01":"MAP_TRAP","M03":"MAP_THREE_BANDS","M07":"MAP_ABANDONED_VILLAGE",
}
ALIVE_ART={"FUNERAL_CART","MAP_TRAP","MAP_THREE_BANDS"}
COMPANIONS={"M13":"fear","M17_FREE":"serious","M19":"fear","M22":"serious","M23":"fear","M25":"serious"}

def tale(scene,raw,run):
    """Return accepted current artwork and no future relationship state.
    Brown outfit stays constant through all Felix story portraits. Green
    standing rig belongs only to independent living roadside encounters.
    """
    hist=felix212.read(raw)
    alive=not hist["dead"] and "felix_dead" not in run.get("flags",())
    sid=scene["id"];base=scene.get("art");portrait=scene.get("portrait")
    key=SCENES.get(sid);add=key if key and (alive or key not in ALIVE_ART) else None
    art="felix214/scenes/ART212_"+add+".webp" if add else base
    if scene.get("speaker")=="Феликс":
        if not alive:portrait=None
        else:
            trusted=hist["trust"]>0 and not hist["grudges"] and not hist["betrayals"]
            mood={
                "F02":"smirk","F03":"serious",
                "F10":"laugh" if trusted else "smirk",
                "F17":"serious","F25":"whisper",
                "M01":"fear","M02":"laugh" if trusted and hist["rescues"]>0 else "guilty",
            }.get(sid,"serious")
            portrait=emotion(mood)
    # A companion portrait is separate from the actual speaker. Do not
    # substitute him for the guard or Pisar or depict someone only heard
    # behind a wall. Elbow trapped M19 justifies fear, NOT facial bruises.
    companion=emotion(COMPANIONS[sid]) if alive and sid in COMPANIONS else None
    return {"art":art,"portrait":portrait,**({"artFallback":base} if add and base else {}),**({"felixCompanion":companion} if companion else {})}

def road(scene,raw):
    state=felix212.read(raw)
    if scene.get("ghost"):return GHOST if state["dead"] else None
    return GREEN if not state["dead"] else None

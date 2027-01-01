export const cardArt405 = {
  "cards": {
  "band": "assets/card097/band.webp",
  "ward": "assets/card097/ward.webp",
  "stab": "assets/card097/stab.webp",
  "oak": "assets/card097/oak.webp",
  "duck": "assets/card097/duck.webp",
  "jab": "assets/card097/jab.webp",
  "c454_001": "assets/card097/c454_001.webp",
  "c454_002": "assets/card097/c454_002.webp",
  "c454_003": "assets/card097/c454_003.webp",
  "c454_038": "assets/card097/c454_038.webp",
  "c454_053": "assets/card097/c454_053.webp",
  "c454_081": "assets/card097/c454_081.webp",
  "c454_101": "assets/card097/c454_101.webp"
} as Record<string,string>,
  "frames": {
    "wax_seals": "",
    "roots": "",
    "ritual": "",
    "scale_armor": "",
    "timber": "",
    "stone_birch": "",
    "blades": "",
    "birch": "",
    "rope": "",
    "iron": ""
  },
  "conditionalCards": {
    "guard": "equipped_shield",
    "ward": "equipped_shield",
    "counter": "equipped_shield",
    "rip": "equipped_shield"
  },
  "frameCategories": {
    "attack": "blades",
    "defense": "iron",
    "dodge": "birch",
    "counter": "stone_birch",
    "tactical": "rope",
    "weapon": "timber",
    "armor": "scale_armor",
    "spell": "ritual",
    "curse": "roots",
    "consumable": "wax_seals"
  }
} as const;

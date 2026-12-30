"""Private 200 experimental rules: authored costs, not production balance."""
# family, rarity (weight within tier), resource count, stamina, hp, wear,
# passive trigger and benefit, possible adverse condition, description
INCANTATIONS = {
 "last_bank_oath": dict(name="Зарок последнего берега",family=["staff"],rarity="MYTHIC",weight=0,exclusive="209_last_bank_oar",price={"bog_amber":1,"ash_dust":1},stamina=16,hp=4,wear=6,benefit="guard",risk="oath_bind",prose="Древко глухо приняло удар. На ладони проступил чужой зарок: долг перед берегом остался."),
 "ash_edge": dict(name="Зольная кромка",family=["short","blunt"],rarity="COMMON",weight=12,price={"ash_dust":1},stamina=9,hp=0,wear=3,benefit="force",risk=None,prose="Пепел въелся в кромку. Дерево и железо поддались."),
 "knot_guard": dict(name="Узел на крови",family=["blunt","staff"],rarity="COMMON",weight=12,price={"bast":1},stamina=8,hp=0,wear=2,benefit="guard",passive="guard",risk=None,prose="Узел на рукояти затянулся. Удар не вывихнул кисть."),
 "silence_step": dict(name="Тихий след",family=["short","long"],rarity="FINE",weight=8,price={"wolf_sinew":1},stamina=10,hp=0,wear=3,benefit="quiet",passive="quiet",risk=None,prose="Волокно погасило скрип. Можно пройти там, где сторож услышал бы обычный шаг."),
 "reed_path": dict(name="Камышовая межа",family=["long","staff"],rarity="FINE",weight=8,price={"bast":1},stamina=12,hp=0,wear=3,benefit="escape",risk=None,prose="Древко ощутило опору, словно под грязью легла тропа."),
 "cold_iron": dict(name="Хладное железо",family=["short","long","blunt"],rarity="FINE",weight=7,price={"iron_strip":1},stamina=8,hp=0,wear=4,benefit="force",risk="cold_blood",prose="Железо стало инеем. Края раны потемнели от холода."),
 "ember_mark": dict(name="Угольный зарок",family=["staff","blunt"],rarity="ENCHANTED",weight=6,price={"bog_amber":1},stamina=14,hp=2,wear=5,benefit="ward",passive="ward",risk=None,prose="Рукоять нагрелась. В темноте что-то отступило от тебя."),
 "oath_chain": dict(name="Клятвенная цепь",family=["short","long"],rarity="ENCHANTED",weight=5,price={"bone_hook":1},stamina=12,hp=3,wear=4,benefit="rally",risk="oath_bind",prose="На металле проступили звенья. Слышится чужая клятва, теперь связанная и с тобой."),
 "marrow_knell": dict(name="Костяной благовест",family=["blunt","staff"],rarity="ENCHANTED",weight=5,price={"marsh_bone":1},stamina=15,hp=4,wear=6,benefit="force",risk="hunter_shadow",prose="Кость внутри рукояти отозвалась низким гулом. Что-то услышало ответ."),
 "mirror_ward": dict(name="Стекло Нави",family=["short","staff"],rarity="ENCHANTED",weight=4,price={"bog_amber":1,"ash_dust":1},stamina=14,hp=3,wear=5,benefit="ward",risk="crooked_sight",prose="Отражение на секунду отвернулось. Морок пропустил тебя, но мир стал чужим."),
 "wolf_breath": dict(name="Волчий выдох",family=["long","short"],rarity="ENCHANTED",weight=4,price={"wolf_sinew":1,"bone_splinters":1},stamina=18,hp=4,wear=6,benefit="escape",risk="ash_thirst",prose="В груди поднялся жар, словно после бега по зимнему лесу. Охотник потерял след."),
 "threshold_break": dict(name="Срыв порога",family=["blunt","staff"],rarity="MYTHIC",weight=2,price={"bog_oak":1,"iron_strip":1},stamina=22,hp=6,wear=9,benefit="break",risk="rust_breath",prose="Запор треснул сам. Пальцы свело, а на оружии за ночь словно проступила ржа."),
 "nameless_flame": dict(name="Безымянный огонь",family=["short","long","staff"],rarity="MYTHIC",weight=1,price={"eternal_ember":1,"bog_amber":1},stamina=24,hp=8,wear=10,benefit="ward",risk="mirror_flesh",prose="Огонь назвал тебя чужим именем. Путь открылся, но в отражении больше не видно прежнего лица."),
}
CURSES = {
 "dead_grip": dict(name="Мёртвая кисть",steps=7,effect="weapon_disabled",methods=["deed","rite"],deed="Помочь другому пленнику; рука вновь слушается."),
 "mirror_flesh": dict(name="Чужой облик",steps=10,effect="appearance_gender",methods=["npc","rite"],deed="Заговор знахаря или дорогой обряд; родной облик сохранён."),
 "mute": dict(name="Безголосье",steps=6,effect="voice_disabled",methods=["npc","rite"],deed="Попросить помощь знакомого без слов."),
 "rust_breath": dict(name="Ржавое дыхание",steps=8,effect="wear",methods=["deed","rite"],deed="Вымыть оружие в проточной воде."),
 "sleepless": dict(name="Бессонная воля",steps=8,effect="stamina_recovery",methods=["npc","rite"],deed="Знахарь возвращает сон."),
 "crooked_sight": dict(name="Кривое зрение",steps=6,effect="perception",methods=["deed","rite"],deed="Довериться наблюдениям спутника."),
 "hunter_shadow": dict(name="Тень охотника",steps=10,effect="pursuit",methods=["deed","rite"],deed="Перейти настоящую границу преследования."),
 "cold_blood": dict(name="Стылые жилы",steps=7,effect="wound",methods=["npc","rite"],deed="Лечение и тепло у знахаря."),
 "oath_bind": dict(name="Чужая клятва",steps=9,effect="social",methods=["deed","rite"],deed="Сдержать обещание или спасти другого."),
 "ash_thirst": dict(name="Зольная жажда",steps=7,effect="stamina_drain",methods=["npc","rite"],deed="Набрать чистой воды и получить помощь."),
}
# Curses expire after meaningful, committed scene decisions or elapsed server time.
# Timer never changes live data or consumes resources. No cheap cure via reload.
CURSE_HOUR_PER_STEP=3
CURE_PRICE={"ash_dust":1,"bog_amber":1}
WEAPON_FAMILIES={
 "knotted_cudgel":"blunt","spiked_club":"blunt","marsh_crusher":"blunt",
 "160_grip_club":"blunt","160_marsh_crusher":"blunt",
 "iron_cleaver":"short","160_watch_cleaver":"short",
 "hunter_spear":"long","polearm_pike":"long","160_leech_spear":"long","160_boundary_pike":"long",
 "ember_brand":"staff","tikh_gate_hook":"long",
}
FINDABLE={"wire","ash_dust","bog_amber","bast","dry_branch","bone_splinters","wolf_sinew","iron_strip","eternal_ember","marsh_bone","bog_oak","bone_hook","scrap_metal","rags","tonic","antivenom","field_wrap","trail_ration"}

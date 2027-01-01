"""Closed test fixtures, not production enemy numbers."""
PROFILES={
 "ordinary":("Лесной сторож",54,["Страж",9,16,[["strike","brace","strike","heavy"],["heavy","strike","brace"]],{"strike":"Подводит дубину снизу","heavy":"Размахивается над плечом","brace":"Прикрывается корой"}]),
 "fast":("Тварь из кустов",43,["Прыжки",8,13,[["strike","strike","heavy"],["strike","brace","strike"]],{"strike":"Дёргается между корнями","heavy":"Сжимается перед прыжком","brace":"Пятится за ствол"}]),
 "heavy":("Каменный громила",85,["Тяжесть",11,27,[["brace","heavy","strike"],["heavy","brace","heavy","strike"]],{"strike":"Ведёт кулак по земле","heavy":"Поднимает оба камня","brace":"Смыкает каменные плечи"}]),
 "magic":("Навья тень",60,["Морок",10,20,[["strike","brace","heavy"],["heavy","strike","strike"]],{"strike":"Туман собирается у ладони","heavy":"Тень проходит сквозь мокрый камень","brace":"Исчезает за пеленой"}]),
 "control":("Вымогатель на меже",58,["Давление",8,17,[["strike","heavy","brace"],["heavy","strike","heavy","brace"]],{"strike":"Проверяет твою стойку","heavy":"Слова сбивают дыхание, рука тянется к вороту","brace":"Закрывает проход"}]),
 "group":("Двое на дороге",76,["Вдвоём",8,15,[["strike","heavy","brace"],["heavy","strike","strike"]],{"strike":"Оба расходятся по сторонам","heavy":"Оба идут на сближение","brace":"Оба укрываются за корнями"}]),
 "gatekeeper":("Гатейник",138,None),
}
def args(kind):
 title,hp,rules=PROFILES[kind]
 return {"enemy_kind":kind,"enemy_hp":hp,"enemy_rules":rules}

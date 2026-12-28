from app.domains.world import buffy246_art as art

def test_portrait_requires_current_actual_reveal():
    assert art.portrait(art.HOUSE,"N5",{})["name"]=="Кузьмич"
    assert art.portrait(art.HOUSE,"N7",{"buffy245State":{"устья":1}}) is None
    assert art.portrait(art.HOUSE,"N13",{})["name"]=="Кузьмич"
    assert art.portrait(art.HOUSE,"N14",{})["name"]=="Кузьмич"
    assert art.portrait(art.HOUSE,"N14",{"buffy245State":{"уголь":1}})["name"]=="Пустодом"
    assert art.portrait(art.HOUSE,"N15",{}) is None
    assert art.portrait(art.HOUSE,"N15",{"buffy245State":{"свобода":1}})["name"]=="Устинья"
    assert art.portrait(art.COURT,"N14",{}) is None
    assert art.portrait(art.COURT,"N15",{})["name"]=="Мышь-стряпчая"
    assert art.portrait(art.MAR_SEA,"N4",{}) is None
    assert art.portrait(art.MAR_SEA,"N5",{})["name"]=="Лука"
    assert art.portrait(art.NINTH,"N2",{}) is None
    assert art.portrait(art.NINTH,"N3",{})["name"]=="Пелагея"
    assert art.portrait("unsupported","N5",{}) is None

def test_exact_nine_thread_current_scene_only():
    assert art.motif(art.NINTH,"N11",{})["src"].endswith("/golden-thread-r2.webp")
    for n in range(25):
        if n!=11:assert art.motif(art.NINTH,f"N{n}",{}) is None
    assert art.motif(art.HOUSE,"N11",{}) is None

def test_seven_nights_guests_only_when_named_currently():
    assert [art.night_portrait(i)["name"] if art.night_portrait(i) else None for i in range(7)]==["Ульяна","Тихон",None,"Тихон","Ульяна",None,None]
    assert art.night_portrait("0") is None

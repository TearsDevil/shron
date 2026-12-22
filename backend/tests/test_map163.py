from app.domains.world.map163 import visited_notes


def test_read_only_travel_notes_include_only_actual_visits():
    catalog={
        "crossed": {"title": "Известное место", "region_id": "left", "secret": "future"},
        "unseen": {"title": "Скрытый путь", "region_id": "right"},
    }
    alternate={"passed": {"title": "Отмеченное место", "location": "other", "choices": [1]}}
    assert visited_notes([],catalog,alternate=alternate)==[]
    assert visited_notes(["crossed","old-save","passed"],catalog,alternate=alternate)==[
        {"id":"crossed","title":"Известное место","regionId":"left"},
        {"id":"old-save"},
        {"id":"passed","title":"Отмеченное место","regionId":"other"},
    ]

"""Read-only public journey notes, derived only from already visited ids.

Never enumerate future event pools or expose private conditions, choices,
outcomes or IDs not already present in the authoritative active trip.
"""


def visited_notes(visited, catalog, *, alternate=None):
    rows = []
    for key in visited:
        event = catalog.get(key) or (alternate or {}).get(key)
        note = {"id": key}
        if isinstance(event, dict):
            title = event.get("title")
            if isinstance(title, str) and title:
                note["title"] = title
            region = event.get("region_id") or event.get("location")
            if isinstance(region, str) and region:
                note["regionId"] = region
        rows.append(note)
    return rows

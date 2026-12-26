from app.api.fate_201 import compose_ending_prose

def test_ending_prefix_no_duplicate():
    assert compose_ending_prose('Туман осел.', 'Туман осел. На берегу тихо.')=='Туман осел. На берегу тихо.'
    assert compose_ending_prose('Туман\n  осел.', 'Туман осел. На берегу тихо.')=='Туман осел. На берегу тихо.'

def test_distinct_observed_receipt_kept():
    assert compose_ending_prose('Ты вернул вещь.', 'В избе снова горит печь.')=='Ты вернул вещь. В избе снова горит печь.'
    assert compose_ending_prose('Ты вернул вещь. В избе снова горит печь.', 'В избе снова горит печь.')=='Ты вернул вещь. В избе снова горит печь.'

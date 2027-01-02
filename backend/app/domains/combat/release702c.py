"""SHR-702C: ordinary ambient Graveyard ambush only. Separate admission gate.
Not the authored grave173 battle, hunting, raid, cargo or a boss.
Caller enforces the existing release560 native settlement invariants and pins 5x3.
"""
from app.core.config import settings
REGION = 'REG_045_ABANDONED_GRAVEYARD'
ENEMY = {REGION: ('ordinary', 14)}
SPECS = {
    REGION: ('ordinary', 2, 'AG', 'Погостные упыри', [
        'Засада', 8, 12,
        [['strike', 'brace', 'heavy'], ['strike', 'heavy', 'brace']],
        {'strike': 'Упырь крадётся меж могил',
         'heavy': 'Упырь замахивается у надгробия',
         'brace': 'Тварь прикрывается за плитой'}
    ])
}
def enabled():
    """Only admit new battles in the new contract; OFF must not block drain."""
    return bool(settings.enable_card702_retained and settings.enable_card702_graveyard)

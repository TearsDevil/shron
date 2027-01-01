"""Closed successor of 470; native adapter chooses admission independently."""
from . import cards454,cards483_rules
VERSION=cards483_rules.VERSION

def start_fixture(*args,**kwargs):return cards454.start_fixture(*args,**kwargs,_rules=VERSION)
def start(*args,**kwargs):return cards454.start(*args,**kwargs,_rules=VERSION)
play=cards454.play
end=cards454.end
redraw=cards454.redraw
retreat=cards454.retreat
legal=cards454.legal
incoming=cards454.incoming
projection=cards454.projection

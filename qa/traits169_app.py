"""Isolated UI QA application; select only an existing contact and wound roll."""
from app.core.config import settings
from app.core.database import engine
from app.domains.world import ridge067, survival
assert settings.app_env == "development" and settings.bot_token == "123456:LOCAL_TEST_BOT" and ridge067.isolated(engine.url)
assert engine.url.host == "127.0.0.1" and not engine.url.query
# Test-only selection of one lawful event/outcome for reproducible UX. All actual
# costs, effect decisions, inventory and combat run in native domains.
import random
class SelectedRoute:
    def __getattr__(self,key):return getattr(random,key)
    def choices(self, population, *args, **kwargs):
        if isinstance(population,list):
            event=next((x for x in population if isinstance(x,dict) and x.get("id")=="PROP_042_EVT_OE_01"),None)
            if event:return [event]
            wound=next((x for x in population if isinstance(x,dict) and "wound" in x),None)
            if wound:return [wound]
        return random.choices(population,*args,**kwargs)
survival.random=SelectedRoute()
from app.api import hunt_087
hunt_087.randbelow=lambda n:n-1
from app.main import app

"""Private localhost/browser QA: a known trail and drop, but all player actions are real."""
from hunt087_app import app
from app.domains.world import hunt_trophies088

# Importing hunt087_app enforces isolated DB / synthetic bot identity first.
hunt_trophies088.roll_percent = lambda: 0

__all__ = ["app"]

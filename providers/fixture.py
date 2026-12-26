"""Offline synthetic provider. Never connects to a host."""
from copy import deepcopy

class FixtureProvider:
    def __init__(self, observations):
        self.observations = deepcopy(observations)

    def call(self, operation, guest):
        if operation != "inspect":
            raise ValueError("Fixture provider supports inspection only")
        return deepcopy(self.observations.get(guest["id"], {"state": None}))
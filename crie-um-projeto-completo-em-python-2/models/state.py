from dataclasses import dataclass
from typing import Optional

from models.location import Location
from models.route import Route, StepInstruction


@dataclass
class NavigationState:
    active_route: Optional[Route] = None
    current_location: Optional[Location] = None
    current_step_index: int = 0

    def set_route(self, route: Route) -> None:
        self.active_route = route
        self.current_step_index = 0

    def current_step(self, route: Route) -> StepInstruction:
        safe_index = min(self.current_step_index, len(route.steps) - 1)
        return route.steps[safe_index]

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import List


class Periodicity(Enum):
    ## defines how often a habit should be done.
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    YEARLY = "yearly"


@dataclass
class Habit:
    ## Data holder for a habit to track
    name: str
    description: str
    periodicity: Periodicity
    created_at: datetime = field(default_factory=datetime.now)
    completions: List[datetime] = field(default_factory=list)

    def complete(self, timestamp: datetime = None) -> None:
        ## recording a completion for this habit
        self.completions.append(timestamp or datetime.now())



#Test
h = Habit(name="test", description="test", periodicity = Periodicity.DAILY)
h.complete()
print(h)


## Wanted habit to be a data holder with no anaylsis methods as that logic will be used in a functional model later

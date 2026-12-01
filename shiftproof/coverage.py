from typing import Annotated

import networkx as nx
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Volunteer(Record):
    name: Label
    skills: list[Label] = Field(min_length=1, max_length=20)


class Station(Record):
    name: Label
    skill: Label
    assigned: Label | None = None


class Roster(Record):
    event: Label
    shift: Label
    volunteers: list[Volunteer] = Field(min_length=1, max_length=60)
    stations: list[Station] = Field(min_length=1, max_length=30)

    @model_validator(mode="after")
    def validate_assignments(self):
        volunteers = {person.name: person for person in self.volunteers}
        if len({name.casefold() for name in volunteers}) != len(self.volunteers):
            raise ValueError("Volunteer names must be distinct.")
        if len({station.name.casefold() for station in self.stations}) != len(self.stations):
            raise ValueError("Station names must be distinct.")
        assigned = set()
        for station in self.stations:
            if station.assigned is None:
                continue
            person = volunteers.get(station.assigned)
            if person is None or station.skill not in person.skills:
                raise ValueError(f"{station.name} has an unknown or unqualified assignee.")
            if station.assigned in assigned:
                raise ValueError("A volunteer can cover only one station during the shift.")
            assigned.add(station.assigned)
        return self


class Request(Record):
    roster: Roster
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


def verify_coverage(roster: Roster, absent: set[str]) -> dict:
    """Maximize coverage, then preserve as many original assignments as possible."""
    source, sink = ("source", ""), ("sink", "")
    graph = nx.DiGraph()
    graph.add_nodes_from([source, sink])
    eligible = {}
    for station in roster.stations:
        seat = ("station", station.name)
        graph.add_edge(source, seat, capacity=1, weight=0)
        eligible[station.name] = []
        for person in roster.volunteers:
            if person.name in absent or station.skill not in person.skills:
                continue
            volunteer = ("volunteer", person.name)
            graph.add_edge(seat, volunteer, capacity=1, weight=int(person.name != station.assigned))
            graph.add_edge(volunteer, sink, capacity=1, weight=0)
            eligible[station.name].append(person.name)

    flow = nx.max_flow_min_cost(graph, source, sink)
    plan = {
        station.name: next(
            (node[1] for node, units in flow[("station", station.name)].items() if units),
            None,
        )
        for station in roster.stations
    }
    gaps = [name for name, person in plan.items() if person is None]
    bottleneck = None
    if gaps:
        # Follow alternate assignments from uncovered stations to find a set
        # with fewer qualified volunteers than seats, regardless of who swaps.
        station_of = {person: name for name, person in plan.items() if person is not None}
        queue = list(gaps)
        affected = set(gaps)
        candidates = set()
        for name in queue:
            for person in eligible[name]:
                candidates.add(person)
                current_station = station_of.get(person)
                if current_station is not None and current_station not in affected:
                    affected.add(current_station)
                    queue.append(current_station)
        bottleneck = {
            "stations": sorted(affected),
            "eligible_volunteers": sorted(candidates),
            "short_by": len(affected) - len(candidates),
        }

    return {
        "total_stations": len(plan),
        "covered_after_cancellation": sum(
            station.assigned is not None and station.assigned not in absent for station in roster.stations
        ),
        "covered_with_plan": len(plan) - len(gaps),
        "stations": [
            {
                "name": station.name,
                "before": station.assigned,
                "after": plan[station.name],
                "qualified_available": eligible[station.name],
            }
            for station in roster.stations
        ],
        "bottleneck": bottleneck,
    }

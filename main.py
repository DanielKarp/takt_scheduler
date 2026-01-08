from typing import List, Dict, Any, Optional
import yaml


SCHEMA_LEN = 4

# Recognised optional tokens when parsing the old text format
DIRECTIONS = {"NB", "SB", "EB", "WB"}
VERSIONS = {"AM", "PM"}

# Line pattern: START END FREQ ROUTE_NAME
# START and END are HH:MM 24-hour, FREQ is integer minutes, ROUTE_NAME is the rest of the line


class Route:
    def __init__(
        self,
        start_time,
        end_time,
        frequency,
        route_name,
        route_version: "Optional[str]" = None,
        route_direction: "Optional[str]" = None,
        exceptions_add: "Optional[List[str]]" = None,
        exceptions_remove: "Optional[List[str]]" = None,
    ):
        self.start_time = str(start_time)
        self.end_time = str(end_time)
        self.frequency = int(frequency)
        self.route_name = str(route_name)
        self.route_version = str(route_version) if route_version else None
        self.route_direction = str(route_direction) if route_direction else None
        # Exceptions: lists of 'HH:MM' strings
        self.exceptions_add = [str(t) for t in (exceptions_add or [])]
        self.exceptions_remove = [str(t) for t in (exceptions_remove or [])]

        self.departures = self.generate_departures()
        self.num_departures = len(self.departures)

    def __repr__(self):
        if self.route_version or self.route_direction:
            extra = []
            if self.route_direction:
                extra.append(self.route_direction)
            if self.route_version:
                extra.append(self.route_version)
        extra_str = " " + " ".join(extra) if extra else ""
        return f"Route({self.route_name}{extra_str}, {self.start_time}-{self.end_time}, every {self.frequency} mins)"

    def generate_departures(self):
        departures = []
        start_hour, start_minute = map(int, self.start_time.split(":"))
        end_hour, end_minute = map(int, self.end_time.split(":"))

        current_hour = start_hour
        current_minute = start_minute

        while (current_hour < end_hour) or (
            current_hour == end_hour and current_minute <= end_minute
        ):
            time_str = f"{current_hour:02}:{current_minute:02}"
            departures.append(Departure(time_str, self))
            current_minute += int(self.frequency)
            while current_minute >= 60:
                current_minute -= 60
                current_hour += 1

        # Apply removals: remove any scheduled departures matching exceptions_remove
        if self.exceptions_remove:
            remove_set = set(self.exceptions_remove)
            departures = [d for d in departures if d.time not in remove_set]

        # Apply additions: add any times in exceptions_add that are not already present
        if self.exceptions_add:
            existing = {d.time for d in departures}
            for t in self.exceptions_add:
                if t not in existing:
                    departures.append(Departure(t, self))

        # Ensure departures are sorted by time
        departures.sort(key=lambda d: d.time)

        return departures

    def departures_by_hour(self, hour):
        departures_in_hour = []
        for departure in self.departures:
            dep_hour = departure.time.split(":")[0]
            if int(dep_hour) == hour:
                departures_in_hour.append(departure)
        return departures_in_hour


class Departure:
    def __init__(self, time, route):
        self.time = time
        self.route = route

    def __repr__(self):
        return f"Departure({self.time}, {self.route.route_name})"


def main():
    routes = parse_input()
    print_full_day_timetable(routes)
    print_summary(routes)


def parse_input():
    routes = []

    with open("timetable.yaml", "r") as file:
        data = yaml.safe_load(file) or {}
    if "routes" not in data or not isinstance(data["routes"], list):
        raise ValueError("YAML timetable must contain a top-level 'routes' list")
    for route in data["routes"]:
        # each route must have start_time, end_time, frequency, route_name
        if not all(
            key in route
            for key in ("start_time", "end_time", "frequency", "route_name")
        ):
            raise ValueError(f"Missing keys in route entry: {route}")
        # support exceptions defined either directly as 'add'/'remove' or under 'exceptions'
        exceptions = route.get("exceptions", {}) or {}
        add_list = (
            route.get("add") if route.get("add") is not None else exceptions.get("add")
        )
        remove_list = (
            route.get("remove")
            if route.get("remove") is not None
            else exceptions.get("remove")
        )

        route = Route(
            start_time=route["start_time"],
            end_time=route["end_time"],
            frequency=str(route["frequency"]),
            route_name=route["route_name"],
            route_version=route.get("route_version"),
            route_direction=route.get("route_direction"),
            exceptions_add=add_list,
            exceptions_remove=remove_list,
        )
        routes.append(route)
    return routes


def gather_departures_by_hour(routes: List[Route]) -> Dict[int, List["Departure"]]:
    """Collect all departures from `routes`, sort by time, and group by hour.

    Returns a dict with keys 0..23 and values lists of `Departure` objects ordered by time.
    """
    all_departures: List[Departure] = []
    for r in routes:
        all_departures.extend(r.departures)

    # Sort by time string "HH:MM" (lexicographic sort works for zero-padded times)
    all_departures.sort(key=lambda d: d.time)

    grouped: Dict[int, List[Departure]] = {h: [] for h in range(24)}
    for d in all_departures:
        hour = int(d.time.split(":")[0])
        grouped[hour].append(d)

    return grouped


def print_full_day_timetable(routes: List[Route]) -> None:
    """Print the full day timetable in a hierarchy by hour.

    - Does not print hours before the first departure or after the last departure.
    - For hours between first and last with no departures, prints "no departures".
    Example:
    7:
       15 - route 1
       20 - route 2
       45 - route 1
       50 - route 2
    8:
       no departures
    9:
       30 - route 3
    """
    grouped = gather_departures_by_hour(routes)

    # Find first and last hour that actually have departures
    hours_with_departures = [h for h, lst in grouped.items() if lst]
    if not hours_with_departures:
        return

    first_hour = min(hours_with_departures)
    last_hour = max(hours_with_departures)

    for hour in range(first_hour, last_hour + 1):
        print(f"{hour}:")
        departures = grouped.get(hour, [])
        if not departures:
            print("   no departures")
            continue
        for d in departures:
            minute = int(d.time.split(":")[1])
            print(f"   {minute} - {d.route.route_name}{' ' + d.route.route_direction if d.route.route_direction else ''}")


def generate_summary(routes: List[Route]) -> Dict[str, Any]:
    """Generate summary statistics for the provided routes.

    Returns a dict containing:
    - `per_route`: mapping route_name -> number of departures
    - `per_hour`: mapping hour -> number of departures (only between first and last departure)
    - `total_departures`: total number of departures
    - `earliest_departure` / `latest_departure`: strings "HH:MM"
    - `busiest_hours`: list of hour(s) with the most departures
    - `least_busy_hours`: list of hour(s) with the fewest departures (within the active range)
    - `avg_per_route`, `avg_per_hour`
    """
    all_departures: List[Departure] = []
    for route in routes:
        all_departures.extend(route.departures)

    # per_route = {route.route_name: route.num_departures for route in routes}
    per_route: Dict[str, int] = {}
    for route in routes:
        per_route[route.route_name] = (
            per_route.get(route.route_name, 0) + route.num_departures
        )

    total = len(all_departures)

    if total == 0:
        return {
            "per_route": per_route,
            "per_hour": {},
            "total_departures": 0,
            "earliest_departure": None,
            "latest_departure": None,
            "busiest_hours": [],
            "least_busy_hours": [],
            "avg_per_route": 0,
            "avg_per_hour": 0,
        }

    all_departures.sort(key=lambda d: d.time)
    earliest = all_departures[0].time
    latest = all_departures[-1].time

    grouped = gather_departures_by_hour(routes)
    hours_with_departures = [h for h, lst in grouped.items() if lst]
    first_hour = min(hours_with_departures)
    last_hour = max(hours_with_departures)

    # per_hour only for the active range
    per_hour = {h: len(grouped.get(h, [])) for h in range(first_hour, last_hour + 1)}

    max_count = max(per_hour.values())
    min_count = min(per_hour.values())
    busiest = [h for h, c in per_hour.items() if c == max_count]
    least_busy = [h for h, c in per_hour.items() if c == min_count]

    avg_per_route = total / len(routes) if routes else 0
    hours_span = last_hour - first_hour + 1
    avg_per_hour = total / hours_span if hours_span > 0 else 0

    summary = {
        "per_route": per_route,
        "per_hour": per_hour,
        "total_departures": total,
        "earliest_departure": earliest,
        "latest_departure": latest,
        "busiest_hours": busiest,
        "least_busy_hours": least_busy,
        "avg_per_route": avg_per_route,
        "avg_per_hour": avg_per_hour,
    }

    return summary


def print_summary(routes: List[Route]) -> None:
    """Print a human-readable summary using `generate_summary`."""
    summary = generate_summary(routes)
    print("Summary:")
    print(f"  Total departures: {summary['total_departures']}")
    print("  Departures per route:")
    for route_name, count in summary["per_route"].items():
        print(f"    {route_name}: {count}")
    print("  Departures per hour (active range):")
    for hour, count in summary["per_hour"].items():
        print(f"    {hour}: {count}")
    print(f"  Earliest departure: {summary['earliest_departure']}")
    print(f"  Latest departure: {summary['latest_departure']}")
    print(f"  Busiest hours: {summary['busiest_hours']}")
    print(f"  Least busy hours: {summary['least_busy_hours']}")
    print(f"  Avg departures per route: {summary['avg_per_route']:.2f}")
    print(f"  Avg departures per hour (active range): {summary['avg_per_hour']:.2f}")


if __name__ == "__main__":
    main()

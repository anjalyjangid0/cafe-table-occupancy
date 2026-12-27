import time

from src.reporting.event_logger import EventLogger


class OccupancyManager:

    def __init__(
        self,
        table_ids,
        occupied_after_seconds=5,
        free_after_seconds=10,
        event_logger=None,
        detection_tolerance_seconds=2
    ):
        self.occupied_after = occupied_after_seconds
        self.free_after = free_after_seconds
        self.detection_tolerance = detection_tolerance_seconds

        self.event_logger = (
            event_logger
            if event_logger is not None
            else EventLogger()
        )

        self.tables = {}

        for table_id in table_ids:
            self.tables[table_id] = {
                "state": "free",
                "person_since": {},
                "person_last_seen": {},
                "previous_person_ids": set(),
                "occupied_since": None,
                "last_seen": None,
                "people_count": 0
            }

    def update(self, people_by_table, now=None):

        if now is None:
            now = time.monotonic()

        results = {}

        # Collect current tracking IDs for every table.
        current_people = {
            table_id: {
                person_id
                for person_id in people_by_table.get(table_id, [])
                if person_id is not None
            }
            for table_id in self.tables
        }

        for table_id, table in self.tables.items():

            previous_state = table["state"]

            person_ids = current_people[table_id]

            people_count = len(person_ids)

            table["people_count"] = people_count

            # Identify people assigned to other tables.
            other_table_people = set()

            for other_id, other_people in current_people.items():
                if other_id != table_id:
                    other_table_people.update(other_people)

            # Remove expired tracks or people who moved tables.
            for person_id in list(table["person_last_seen"]):

                last_seen = table["person_last_seen"][person_id]

                expired = (
                    person_id not in person_ids
                    and now - last_seen > self.detection_tolerance
                )

                moved = (
                    person_id in other_table_people
                    and person_id not in person_ids
                )

                if expired or moved:

                    table["person_last_seen"].pop(
                        person_id, None
                    )

                    table["person_since"].pop(
                        person_id, None
                    )

            # Maintain individual person entry timestamps.
            for person_id in person_ids:

                if (
                    person_id not in table["person_since"]
                    or (
                        person_id not in table["previous_person_ids"]
                        and now - table["person_last_seen"].get(
                            person_id, now
                        ) > self.detection_tolerance
                    )
                ):

                    table["person_since"][person_id] = now

                table["person_last_seen"][person_id] = now

            # Remember IDs detected in the current observation.
            table["previous_person_ids"] = person_ids.copy()

            # CASE 1: People detected.
            if people_count > 0:

                table["last_seen"] = now

                if table["state"] == "free":

                    # Only currently detected people can
                    # confirm occupancy.
                    qualified_people = [
                        table["person_since"][person_id]
                        for person_id in person_ids
                        if now - table["person_since"][person_id]
                        >= self.occupied_after
                    ]

                    if qualified_people:

                        table["state"] = "occupied"

                        table["occupied_since"] = min(
                            qualified_people
                        )

            # CASE 2: No people detected.
            elif table["state"] == "occupied":

                elapsed = now - table["last_seen"]

                if elapsed >= self.free_after:

                    table["state"] = "free"

            # Calculate occupancy duration.
            occupied_for = 0

            if table["occupied_since"] is not None:

                occupied_for = round(
                    now - table["occupied_since"],
                    2
                )

            # Log actual state changes.
            if previous_state != table["state"]:

                self.event_logger.log_event(
                    table_id=table_id,
                    state=table["state"],
                    people=people_count,
                    occupied_for_s=occupied_for
                )

            # Reset after completing an occupancy session.
            if table["state"] == "free":

                table["occupied_since"] = None

                occupied_for = 0

                if previous_state == "occupied":

                    table["last_seen"] = None
                    table["person_since"].clear()
                    table["person_last_seen"].clear()
                    table["previous_person_ids"].clear()

            results[table_id] = {
                "state": table["state"],
                "people": people_count,
                "occupied_for_s": occupied_for
            }

        return results

    def reset_observation(self, now=None):

        """Reset observation timers after a stream interruption."""

        if now is None:
            now = time.monotonic()

        for table in self.tables.values():

            table["person_since"].clear()
            table["person_last_seen"].clear()
            table["previous_person_ids"].clear()

            if table["state"] == "occupied":

                table["last_seen"] = now

            else:

                table["last_seen"] = None

    def get_all(self):

        results = {}

        now = time.monotonic()

        for table_id, table in self.tables.items():

            occupied_for = 0

            if table["occupied_since"] is not None:

                occupied_for = round(
                    now - table["occupied_since"],
                    2
                )

            results[table_id] = {
                "state": table["state"],
                "people": table["people_count"],
                "occupied_for_s": occupied_for
            }

        return results
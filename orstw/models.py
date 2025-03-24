from typing import Optional

class Order():
    id: int
    Q: float
    P: float
    D: int
    R: list[float]

    def __init__(self, id, Q, P, D, R):
        self.id = id
        self.Q = Q
        self.P = P
        self.D = D
        self.R = R

class Stage():
    def __init__(self, minute_per_period, n_periods) -> None:
        self.minute_per_period = minute_per_period
        self.n_periods = n_periods
        self.busy_times = {}  # day -> list of (start_time, end_time)

    def find_available_slot_backward(
        self, processing_time, latest_end_time, earliest_start_time=0
    ):
        print(
            f"Attempting to schedule backward from {latest_end_time} to {earliest_start_time} with processing time {processing_time}."
        )
        current_end_time = latest_end_time
        while current_end_time >= earliest_start_time:
            total_available_time = 0
            schedule_slots = []
            temp_end_time = current_end_time

            while (
                total_available_time < processing_time
                and temp_end_time >= earliest_start_time
            ):
                current_day = int(temp_end_time // self.minute_per_period)
                day_start_time = current_day * self.minute_per_period
                day_end_time = day_start_time + self.minute_per_period
                day_current_end_time = min(temp_end_time, day_end_time)
                day_current_start_time = max(day_start_time, earliest_start_time)
                day_available_slots = self.get_free_intervals_on_day(
                    current_day, day_current_start_time, day_current_end_time
                )

                # Iterate over free intervals in reverse order
                for interval_start, interval_end in reversed(day_available_slots):
                    if interval_end > temp_end_time:
                        interval_end = temp_end_time
                    if interval_end <= interval_start:
                        continue
                    interval_duration = interval_end - interval_start
                    time_to_use = min(
                        interval_duration, processing_time - total_available_time
                    )
                    if time_to_use <= 0:
                        continue
                    total_available_time += time_to_use
                    schedule_slots.append((interval_end - time_to_use, interval_end))
                    temp_end_time = interval_end - time_to_use
                    if total_available_time >= processing_time:
                        # Found sufficient time
                        # start_time = schedule_slots[-1][0]
                        # end_time = schedule_slots[0][1]
                        sorted_schedule_slots = sorted(schedule_slots, key=lambda x: x[0])
                        return sorted_schedule_slots
                # Move to previous day
                temp_end_time = day_start_time - 1
            # If we reach here, we didn't find enough time
            current_end_time -= self.minute_per_period  # Move back one day
        return None

    def find_available_slot_forward(
        self, processing_time, earliest_start_time, latest_end_time=None
    ):
        print(
            f"Attempting to schedule forward from {earliest_start_time} with processing time {processing_time}."
        )
        temp_start_time = earliest_start_time
        while temp_start_time < (latest_end_time if latest_end_time else float("inf")):
            total_available_time = 0
            schedule_slots = []
            current_time = temp_start_time

            while total_available_time < processing_time:
                current_day = int(current_time // self.minute_per_period)
                if current_day >= self.n_periods:
                    return None  # Exceeded the allowed scheduling period
                day_start_time = current_day * self.minute_per_period
                day_end_time = day_start_time + self.minute_per_period
                day_current_start_time = max(current_time, day_start_time)
                day_current_end_time = (
                    min(day_end_time, latest_end_time)
                    if latest_end_time
                    else day_end_time
                )

                day_available_slots = self.get_free_intervals_on_day(
                    current_day, day_current_start_time, day_current_end_time
                )

                found_slot = False
                for interval_start, interval_end in day_available_slots:
                    if interval_start < current_time:
                        interval_start = current_time
                    if interval_end <= interval_start:
                        continue
                    interval_duration = interval_end - interval_start
                    time_to_use = min(
                        interval_duration, processing_time - total_available_time
                    )
                    if time_to_use <= 0:
                        continue
                    total_available_time += time_to_use
                    schedule_slots.append(
                        (interval_start, interval_start + time_to_use)
                    )
                    current_time = interval_start + time_to_use
                    found_slot = True
                    if total_available_time >= processing_time:
                        # Found sufficient time
                        # start_time = schedule_slots[0][0]
                        # end_time = schedule_slots[-1][1]
                        sorted_schedule_slots = sorted(schedule_slots, key=lambda x: x[0])
                        return sorted_schedule_slots
                if not found_slot:
                    # No available slot found on this day, move to next day
                    current_time = day_end_time
            # If we reach here, we didn't find enough time starting from temp_start_time
            # Move temp_start_time to the end of the last considered interval
            temp_start_time = current_time
        return None

    def get_free_intervals_on_day(self, day, day_start_time, day_end_time):
        if day < 0 or day >= self.n_periods:
            return []
        busy_intervals = self.busy_times.get(day, [])
        intervals = busy_intervals + [(day_end_time, day_end_time)]
        intervals.sort(key=lambda x: x[0])
        free_intervals = []
        previous_end = day_start_time
        for start, end in intervals:
            if previous_end < start:
                free_intervals.append((previous_end, start))
            previous_end = max(previous_end, end)
            if previous_end >= day_end_time:
                break
        return free_intervals

    def schedule_job(self, intervals):
        for start, end in intervals:
            current_day = int(start // self.minute_per_period)
            if current_day not in self.busy_times:
                self.busy_times[current_day] = []
            self.busy_times[current_day].append((start, end))
            self.busy_times[current_day].sort(key=lambda x: x[0])

            merged_intervals = []
            for interval in self.busy_times[current_day]:
                if not merged_intervals or merged_intervals[-1][1] < interval[0]:
                    merged_intervals.append(interval)
                else:
                    merged_intervals[-1] = (
                        merged_intervals[-1][0],
                        max(merged_intervals[-1][1], interval[1]),
                    )
            self.busy_times[current_day] = merged_intervals

class TimeSlot():
    start_time: int
    end_time: int
    def __init__(self, start_time, end_time):
        self.start_time = start_time
        self.end_time = end_time

class HeuristicOrderStage():
    stage_id: int
    process_periods: Optional[list[TimeSlot]]
    def __init__(self, stage_id, process_periods):
        self.stage_id = stage_id
        self.process_periods = process_periods

class HeuristicOrder():
    order_id: int
    deadline: int
    earlyPanalty: float
    latePanalty: float
    stages: list[HeuristicOrderStage]

    def __init__(self, order_id, deadline, earlyPanalty, latePanalty, stages):
        self.order_id = order_id
        self.deadline = deadline
        self.earlyPanalty = earlyPanalty
        self.latePanalty = latePanalty
        self.stages = stages
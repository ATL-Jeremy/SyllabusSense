"""Deadline-aware study planning across a bounded multi-week horizon."""
from datetime import date, timedelta

DEFAULT_ESTIMATE_HOURS = 3.0
EPS = 1e-8
MAX_PLAN_DAYS = 180  # Limit DB writes/plan size for a long or malformed syllabus.


def generate_plan(tasks, weekly_capacities, start, end, priority_fn,
                  session_length=1.0, previously_completed=None):
    """Plan from start through end (inclusive), repeating weekday availability.

    Return (planned blocks, genuinely unallocated hours for due dates in the
    horizon, assignment IDs using fallback estimates). Existing completed
    calendar blocks consume capacity and count toward the respective task.
    """
    if not 0.25 <= float(session_length) <= 4.0:
        raise ValueError('Study block must be between 15 minutes and 4 hours')
    if len(weekly_capacities) != 7:
        raise ValueError('Seven weekday capacities, Monday through Sunday, are required')
    if not isinstance(start, date) or not isinstance(end, date) or end < start:
        raise ValueError('Invalid planning date range')
    if (end - start).days >= MAX_PLAN_DAYS:
        raise ValueError('Planning period is too long')
    completed_by_task, occupied = {}, {}
    for s in previously_completed or []:
        if s['completed'] and start <= s['day'] <= end:
            completed_by_task[s['assignment_id']] = completed_by_task.get(s['assignment_id'], 0.0) + float(s['hours'])
            occupied[s['day']] = occupied.get(s['day'], 0.0) + float(s['hours'])
    remaining, eligible, assumed = {}, {}, []
    for task in tasks:
        due = task.get('due')
        if task['completed'] or not isinstance(due, date) or due > end + timedelta(days=1):
            continue
        amount = task['hours']
        if amount is None:
            amount = DEFAULT_ESTIMATE_HOURS
            assumed.append(task['id'])
        amount = round(max(0.0, float(amount) - completed_by_task.get(task['id'], 0)), 2)
        if amount > EPS:
            remaining[task['id']] = amount
            eligible[task['id']] = task
    planned = []
    for offset in range((end-start).days + 1):
        day = start + timedelta(days=offset)
        available = float(weekly_capacities[day.weekday()])
        space = round(max(0.0, available - occupied.get(day, 0.0)), 2)
        scheduled_today = {}
        while space >= .25 - EPS:
            choices = [t for t in eligible.values()
                       if remaining[t['id']] >= .25 - EPS and day < t['due']]
            if not choices:
                break
            def order(t):
                tid = t['id']
                remaining_days = max(1, (t['due'] - day).days)
                pressure = remaining[tid] / remaining_days
                return (scheduled_today.get(tid, 0), -pressure, t['due'], -priority_fn(t), tid)
            task = min(choices, key=order)
            tid = task['id']
            length = round(min(float(session_length), remaining[tid], space), 2)
            if length < .25 - EPS:
                break
            planned.append({'assignment_id':tid, 'day':day, 'hours':length, 'completed':False})
            remaining[tid] = round(remaining[tid] - length, 2)
            space = round(space - length, 2)
            scheduled_today[tid] = scheduled_today.get(tid, 0) + 1
    shortages = {tid:h for tid,h in remaining.items() if h > EPS}
    return planned, shortages, assumed


def generate_week(tasks, capacities, start, priority_fn, session_length=1.0,
                  previously_completed=None):
    """Compatibility helper for existing seven-day-only callers."""
    if len(capacities) != 7:
        raise ValueError('Exactly seven daily capacities are required')
    weekdays = [0.0] * 7
    for i, hours in enumerate(capacities):
        weekdays[(start + timedelta(days=i)).weekday()] = float(hours)
    return generate_plan(tasks, weekdays, start, start + timedelta(days=6),
                         priority_fn, session_length, previously_completed)

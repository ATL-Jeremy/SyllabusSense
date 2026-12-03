"""Transparent, bounded heuristic for ordering unfinished assignments."""
from datetime import date


def calculate_priority(task, today=None):
    today = today or date.today()
    days = (task['due'] - today).days
    # Continuous decay distinguishes distant deadlines rather than putting all
    # assignments > 14 days away in one bucket. Today's urgency is 38 points.
    urgency = 40.0 if days < 0 else 38.0 / (1.0 + days / 20.0)
    weight = min(max(float(task['weight']), 0), 40) / 40 * 25 if task['weight'] is not None else 12.5
    confidence = (5 - int(task['confidence'])) / 4 * 20 if task['confidence'] is not None else 10
    hours = min(max(float(task['hours']), 0), 10) / 10 * 10 if task['hours'] is not None else 5
    manual = {'High': 5, 'Medium': 3, 'Low': 1}.get(task['priority'], 3)
    return round(urgency + weight + confidence + hours + manual, 1)

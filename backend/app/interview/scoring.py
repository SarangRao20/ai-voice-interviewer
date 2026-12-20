"""Transparent rubric coverage, not a hiring recommendation."""


def summarize(criteria: list[dict]) -> dict:
    points = [p for c in criteria if not c.get('supplemental') for p in c['points']]
    counts = {key: sum(p['result'] == key for p in points) for key in ('supported', 'partial', 'incorrect')}
    assessed = sum(counts.values())
    return {
        **counts,
        'unresolved': len(points) - assessed,
        'total': len(points),
        'coveragePercent': round(100 * assessed / len(points)) if points else None,
        'demonstratedPercent': round(100 * counts['supported'] / len(points)) if points else None,
    }

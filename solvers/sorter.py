"""
sorter.py -- Stable Merge Sort for shipment prioritization.

Implements top-down divide-and-conquer merge sort rather than Python's built-in
Timsort so the sorting behavior and invariants are explicit and easy to analyze.

Time complexity : O(n log n) across best, average, and worst cases
Space complexity: O(n) auxiliary space for merged slices
"""


def stable_merge_sort(records, key_fn=lambda item: item, descending=False):
    """Return a new sorted list while preserving the relative order of ties."""
    if len(records) <= 1:
        return list(records)

    midpoint = len(records) // 2
    left_half = stable_merge_sort(records[:midpoint], key_fn, descending)
    right_half = stable_merge_sort(records[midpoint:], key_fn, descending)
    return _merge_halves(left_half, right_half, key_fn, descending)


def _merge_halves(left_half, right_half, key_fn, descending):
    """Combine two pre-sorted lists into a single stably ordered list."""
    merged = []
    left_idx = 0
    right_idx = 0

    while left_idx < len(left_half) and right_idx < len(right_half):
        left_key = key_fn(left_half[left_idx])
        right_key = key_fn(right_half[right_idx])

        # Prefer left_half on equality so the sort remains stable.
        pick_left = (left_key >= right_key) if descending else (left_key <= right_key)
        if pick_left:
            merged.append(left_half[left_idx])
            left_idx += 1
        else:
            merged.append(right_half[right_idx])
            right_idx += 1

    merged.extend(left_half[left_idx:])
    merged.extend(right_half[right_idx:])
    return merged

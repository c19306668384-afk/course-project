"""Task parsing, geometry and validation independent of ROS."""

import math


COLORS = ('red', 'blue', 'green')
POSITIONS = ('1', '2', '3')


def parse_order(value, allowed, label):
    """Parse a comma-separated task order and require every item exactly once."""
    if isinstance(value, (list, tuple)):
        items = [str(item).strip().lower() for item in value]
    elif isinstance(value, str):
        items = [item.strip().lower() for item in value.split(',')]
    else:
        raise ValueError('{} must be a comma-separated string or a list'.format(label))

    if tuple(allowed) == POSITIONS:
        items = [
            item[3:] if item in ('pos1', 'pos2', 'pos3') else item
            for item in items
        ]

    if len(items) != len(allowed) or set(items) != set(allowed):
        raise ValueError(
            '{} must contain each of {} exactly once; received {!r}'.format(
                label, ', '.join(allowed), items))
    return tuple(items)


def pair_orders(color_order, place_order):
    """Pair each drawn color with the placement region at the same sequence index."""
    if len(color_order) != len(place_order):
        raise ValueError('color and placement orders must have the same length')
    return tuple(zip(color_order, place_order))


def point_in_base_after_rotation(point, base_turn_degrees):
    """Express a fixed point in the robot base frame after a planar base turn."""
    angle = math.radians(float(base_turn_degrees))
    x, y, z = point
    return (
        math.cos(angle) * x + math.sin(angle) * y,
        -math.sin(angle) * x + math.cos(angle) * y,
        z)


def parse_vector(value, label):
    """Convert a three-element ROS parameter to a finite float vector."""
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        raise ValueError('{} must contain exactly three numeric values'.format(label))
    if any(isinstance(component, str) and
           component.strip().upper() == 'UNCONFIGURED'
           for component in value):
        raise ValueError(
            '{} must be calibrated before enabling arm motion'.format(label))
    try:
        vector = tuple(float(component) for component in value)
    except (TypeError, ValueError):
        raise ValueError('{} must contain exactly three numeric values'.format(label))
    if any(component != component or abs(component) == float('inf') for component in vector):
        raise ValueError('{} must contain finite values'.format(label))
    return vector


def parse_workspace(value):
    """Validate minimum and maximum XYZ vectors for the calibrated arm workspace."""
    if not isinstance(value, dict) or 'min' not in value or 'max' not in value:
        raise ValueError('workspace_bounds must define min and max XYZ vectors')
    minimum = parse_vector(value['min'], 'workspace_bounds.min')
    maximum = parse_vector(value['max'], 'workspace_bounds.max')
    if any(low >= high for low, high in zip(minimum, maximum)):
        raise ValueError('each workspace_bounds.min value must be below its max value')
    return minimum, maximum

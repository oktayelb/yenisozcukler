from votes.models import Vote

ACTION_TO_VALUE = {label.lower(): value for value, label in Vote.VALUE_CHOICES}
VALUE_TO_ACTION = {value: label.lower() for value, label in Vote.VALUE_CHOICES}

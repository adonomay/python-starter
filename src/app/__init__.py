import random
from collections import Counter


class DuplicateParticipantError(Exception):
    """Raised when the participant list contains duplicate names."""


class NotEnoughParticipantsError(Exception):
    """Raised when fewer than 3 participants are provided."""


def get_secret_santa_assignments(participants: list[str]) -> dict[str, str]:
    """Assign each participant a recipient to buy a gift for.

    Returns {giver: recipient} where nobody is their own Secret Santa.
    Uses random shuffling; expected attempts converge to e (~2.7) as n grows.

    Raises DuplicateParticipantError if any names repeat.
    Raises NotEnoughParticipantsError if fewer than 2 participants are provided.
    """

    # Reporting duplicates is a little more code to maintain, but
    # it makes correcting the bad input much easier for the end user
    duplicates = [p for p, count in Counter(participants).items() if count > 1]
    if duplicates:
        raise DuplicateParticipantError(f"Duplicate participants: {sorted(duplicates)}")

    if len(participants) < 3:
        raise NotEnoughParticipantsError(
            "Secret Santa requires at least 3 participants"
        )

    # random.shuffle mutates in-place; we must keep the original list intact for pairing
    # givers with recipients
    recipients = participants.copy()
    while any(giver == recipient for giver, recipient in zip(participants, recipients)):
        random.shuffle(recipients)

    return dict(zip(participants, recipients))

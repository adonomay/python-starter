import random
from collections import Counter

_MAX_ATTEMPTS = 1000
MINIMUM_PARTICIPANTS = 3


class DuplicateParticipantError(Exception):
    """Raised when the participant list contains duplicate names."""


class NotEnoughParticipantsError(Exception):
    """Raised when there aren't enough participants for Secret Santa."""


class NoValidAssignmentError(Exception):
    """Raised when previous year giver-recipient pairs make valid assignment impossible."""


def get_secret_santa_assignment_map(
    participants: list[str],
    previous_year_assignment_maps: list[dict[str, str]] | None = None,
) -> dict[str, str]:
    """Assign each participant a recipient to buy a gift for.

    Returns {giver: recipient} where nobody is their own Secret Santa
    and no giver-recipient pair repeats within the provided recent years.

    Raises DuplicateParticipantError if any names repeat.
    Raises NotEnoughParticipantsError if fewer than 3 participants are provided.
    Raises NoValidAssignmentError if history constraints make assignment impossible.
    """

    # Reporting duplicates is a little more code to maintain, but
    # it makes correcting the bad input much easier for the end user
    duplicates = [p for p, count in Counter(participants).items() if count > 1]
    if duplicates:
        raise DuplicateParticipantError(f"Duplicate participants: {sorted(duplicates)}")

    if len(participants) < MINIMUM_PARTICIPANTS:
        raise NotEnoughParticipantsError(
            f"Secret Santa requires at least {MINIMUM_PARTICIPANTS} participants"
        )

    forbidden = {
        (giver, recipient)
        for past_map in (previous_year_assignment_maps or [])
        for giver, recipient in past_map.items()
    }

    # random.shuffle mutates in-place; we must keep the original list intact for pairing
    # givers with recipients
    recipients = participants.copy()
    # The probability that a random shuffle is a valid derangement converges to 1/e (~36.8%)
    # regardless of n, so expected attempts is ~e (~2.7) for any list size. _MAX_ATTEMPTS is
    # therefore not a search budget that needs scaling — it's an impossibility detector.
    for _ in range(_MAX_ATTEMPTS):
        random.shuffle(recipients)
        assignment = dict(zip(participants, recipients))
        if all(
            giver != recipient and (giver, recipient) not in forbidden
            for giver, recipient in assignment.items()
        ):
            return assignment

    raise NoValidAssignmentError(
        "No valid assignment exists given the history constraints"
    )


previous_secret_santa_assignment_maps = []


def get_secret_santa_assignment_map_with_no_repeats_from_the_previous_two_years(
    participants: list[str],
) -> dict[str, str]:
    last_two_years_assignment_maps = previous_secret_santa_assignment_maps[-2:]
    this_year_map = get_secret_santa_assignment_map(
        participants, last_two_years_assignment_maps
    )
    previous_secret_santa_assignment_maps.append(this_year_map)
    return this_year_map
